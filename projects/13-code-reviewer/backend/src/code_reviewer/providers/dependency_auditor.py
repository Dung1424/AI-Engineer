"""Bộ kiểm tra lỗ hổng thư viện (Dependency CVE Audit) tự động qua API mở OSV.dev (0 API key, 0 AI token)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import json
import re
from pathlib import Path

import httpx

from code_reviewer.domain.models import DiffFile, ReviewFinding

OSV_BATCH_URL = "https://api.osv.dev/v1/querybatch"
OSV_VULN_URL = "https://api.osv.dev/v1/vulns"

MANIFEST_FILENAMES = {
    "package.json",
    "composer.json",
    "requirements.txt",
    "requirements-dev.txt",
    "requirements-prod.txt",
    "pyproject.toml",
    "go.mod",
    "cargo.toml",
    "pubspec.yaml",
}

MAX_DEPS_TO_AUDIT = 150
MAX_VULN_DETAILS = 20

REQ_LINE_RE = re.compile(
    r"^\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]+\])?\s*(?:==|>=|~=)\s*([0-9][A-Za-z0-9_.\-+]*)"
)
GO_MOD_LINE_RE = re.compile(r"^\s*(?:require\s+)?([a-zA-Z0-9.\-/_]+)\s+v([0-9]+\.[0-9]+\.[0-9A-Za-z.\-+]+)")
CARGO_DEP_RE = re.compile(
    r'^\s*([A-Za-z0-9_\-]+)\s*=\s*(?:"[\^~>=<\s]*([0-9]+\.[0-9]+(?:\.[0-9]+)?)"|\{[^}]*version\s*=\s*"[\^~>=<\s]*([0-9]+\.[0-9]+(?:\.[0-9]+)?)")'
)
PUBSPEC_DEP_RE = re.compile(
    r"^\s{2}([a-zA-Z0-9_\-]+)\s*:\s*['\"]?[\^~>=<\s]*([0-9]+\.[0-9]+(?:\.[0-9]+)?)"
)
CSPROJ_PKG_RE = re.compile(
    r'<PackageReference\s+[^>]*Include\s*=\s*"([^"]+)"[^>]*Version\s*=\s*"([^"]+)"',
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DependencySpec:
    ecosystem: str
    name: str
    version: str
    file: str
    line: int
    evidence: str


def is_manifest_file(rel_path: str) -> bool:
    name = Path(rel_path.replace("\\", "/")).name.lower()
    return name in MANIFEST_FILENAMES or name.endswith(".csproj")


def _clean_version(raw: str) -> str | None:
    text = raw.strip().strip('"').strip("'")
    if not text or text.startswith(("workspace:", "file:", "git+", "http:", "https:", "link:", "*")):
        return None
    if text.lower() in {"latest", "next", "dev-main", "dev-master"}:
        return None
    # Nếu là khoảng (VD: ">=1.2.0 <2.0.0" hoặc "^10.10 || ^11.0"), lấy phiên bản đầu tiên cụ thể
    first_part = re.split(r"\s*\|\|\s*|\s*,\s*|\s+", text)[0]
    m = re.search(r"([0-9]+(?:\.[0-9]+){1,2}(?:-[A-Za-z0-9.]+)?)", first_part)
    if not m:
        return None
    ver = m.group(1)
    # Chuẩn hóa dạng 2 số (VD: "10.10" -> "10.10.0") cho semver
    if ver.count(".") == 1 and "-" not in ver:
        ver = f"{ver}.0"
    return ver


def _find_json_key_line(lines: list[str], key: str) -> int:
    needle = f'"{key}"'
    for idx, line in enumerate(lines, start=1):
        if needle in line:
            return idx
    return 1


def _parse_json_manifest(
    df: DiffFile, lines: list[str], ecosystem: str, sections: tuple[str, ...], skip_prefixes: tuple[str, ...] = ()
) -> list[DependencySpec]:
    try:
        data = json.loads("\n".join(lines))
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []

    deps: list[DependencySpec] = []
    for sec in sections:
        block = data.get(sec)
        if not isinstance(block, dict):
            continue
        for pkg_name, raw_ver in block.items():
            if not isinstance(pkg_name, str) or not isinstance(raw_ver, str):
                continue
            low = pkg_name.lower()
            if low == "php" or any(low.startswith(pref) for pref in skip_prefixes):
                continue
            ver = _clean_version(raw_ver)
            if not ver:
                continue
            ln = _find_json_key_line(lines, pkg_name)
            deps.append(
                DependencySpec(
                    ecosystem=ecosystem,
                    name=pkg_name,
                    version=ver,
                    file=df.path,
                    line=ln,
                    evidence=lines[ln - 1].strip()[:140],
                )
            )
    return deps


def extract_dependencies_from_files(files: list[DiffFile]) -> list[DependencySpec]:
    """Trích xuất danh sách thư viện & số dòng chính xác từ 8 loại manifest phổ biến."""
    deps: list[DependencySpec] = []
    seen: set[tuple[str, str, str]] = set()

    for df in files:
        if not is_manifest_file(df.path):
            continue
        lines = [dl.content for h in df.hunks for dl in h.lines if dl.kind != "del"]
        if not lines:
            continue
        filename = Path(df.path).name.lower()
        found: list[DependencySpec] = []

        if filename == "package.json":
            found = _parse_json_manifest(df, lines, "npm", ("dependencies", "devDependencies"))
        elif filename == "composer.json":
            found = _parse_json_manifest(
                df, lines, "Packagist", ("require", "require-dev"), skip_prefixes=("ext-", "lib-")
            )
        elif filename.startswith("requirements") and filename.endswith(".txt"):
            for idx, line in enumerate(lines, start=1):
                s = line.strip()
                if not s or s.startswith("#") or s.startswith("-"):
                    continue
                m = REQ_LINE_RE.match(s)
                if m:
                    found.append(
                        DependencySpec("PyPI", m.group(1), m.group(2), df.path, idx, s[:140])
                    )
        elif filename == "pyproject.toml":
            in_deps = False
            for idx, line in enumerate(lines, start=1):
                s = line.strip()
                if re.match(r"^dependencies\s*=\s*\[", s):
                    in_deps = True
                if in_deps:
                    for quoted in re.findall(r'["\']([^"\']+)["\']', s):
                        m = REQ_LINE_RE.match(quoted)
                        if m:
                            found.append(
                                DependencySpec("PyPI", m.group(1), m.group(2), df.path, idx, s[:140])
                            )
                    if "]" in s:
                        in_deps = False
        elif filename == "go.mod":
            for idx, line in enumerate(lines, start=1):
                s = line.strip()
                if not s or s.startswith("//"):
                    continue
                m = GO_MOD_LINE_RE.match(s)
                if m:
                    found.append(
                        DependencySpec("Go", m.group(1), m.group(2), df.path, idx, s[:140])
                    )
        elif filename == "cargo.toml":
            in_deps = False
            for idx, line in enumerate(lines, start=1):
                s = line.strip()
                if s.startswith("["):
                    in_deps = "dependencies" in s.lower()
                    continue
                if in_deps:
                    m = CARGO_DEP_RE.match(s)
                    if m:
                        ver = m.group(2) or m.group(3)
                        if ver:
                            found.append(
                                DependencySpec("crates.io", m.group(1), ver, df.path, idx, s[:140])
                            )
        elif filename == "pubspec.yaml":
            in_deps = False
            for idx, line in enumerate(lines, start=1):
                if re.match(r"^(?:dependencies|dev_dependencies)\s*:", line):
                    in_deps = True
                    continue
                if line and not line[0].isspace():
                    in_deps = False
                if in_deps:
                    m = PUBSPEC_DEP_RE.match(line)
                    if m and m.group(1) not in {"flutter", "sdk"}:
                        ver = _clean_version(m.group(2))
                        if ver:
                            found.append(
                                DependencySpec("Pub", m.group(1), ver, df.path, idx, line.strip()[:140])
                            )
        elif filename.endswith(".csproj"):
            for idx, line in enumerate(lines, start=1):
                m = CSPROJ_PKG_RE.search(line)
                if m:
                    ver = _clean_version(m.group(2))
                    if ver:
                        found.append(
                            DependencySpec("NuGet", m.group(1), ver, df.path, idx, line.strip()[:140])
                        )

        for dep in found:
            key = (dep.ecosystem, dep.name.lower(), dep.version)
            if key not in seen:
                seen.add(key)
                deps.append(dep)
                if len(deps) >= MAX_DEPS_TO_AUDIT:
                    return deps

    return deps


def _map_osv_severity(detail: dict) -> str:
    db_sev = str(detail.get("database_specific", {}).get("severity", "")).upper()
    if db_sev == "CRITICAL":
        return "critical"
    if db_sev == "HIGH":
        return "high"
    if db_sev in {"MODERATE", "MEDIUM"}:
        return "medium"
    if db_sev == "LOW":
        return "low"

    # Nếu không có nhãn chữ, đọc thử điểm số trong severity[].score
    for item in detail.get("severity", []):
        score_str = str(item.get("score", ""))
        try:
            score = float(score_str)
            if score >= 9.0:
                return "critical"
            if score >= 7.0:
                return "high"
            if score >= 4.0:
                return "medium"
            return "low"
        except ValueError:
            continue
    return "high"


def _extract_fixed_version(detail: dict, pkg_name: str) -> str:
    target = pkg_name.lower()
    for aff in detail.get("affected", []):
        name = str(aff.get("package", {}).get("name", "")).lower()
        if name and name != target:
            continue
        for rng in aff.get("ranges", []):
            for ev in rng.get("events", []):
                if ev.get("fixed"):
                    return str(ev["fixed"])
    return ""


def _pick_display_cve(detail: dict, vuln_id: str) -> str:
    aliases = detail.get("aliases", []) or []
    for alias in aliases:
        if isinstance(alias, str) and alias.startswith("CVE-"):
            return alias
    return vuln_id


def audit_dependencies_osv(
    files: list[DiffFile],
    *,
    enabled: bool = True,
    timeout_s: float = 8.0,
) -> tuple[list[ReviewFinding], int]:
    """
    Quét lỗ hổng CVE thật cho toàn bộ thư viện qua API OSV.dev (miễn phí, không cần API key).
    Trả về `(findings, dependencies_checked_count)`.
    Nếu offline / timeout sẽ trả danh sách rỗng an toàn mà không làm lỗi luồng quét chính.
    """
    deps = extract_dependencies_from_files(files)
    if not deps or not enabled:
        return [], len(deps)

    queries = [
        {"package": {"name": d.name, "ecosystem": d.ecosystem}, "version": d.version}
        for d in deps
    ]

    try:
        with httpx.Client(timeout=timeout_s) as client:
            batch_resp = client.post(OSV_BATCH_URL, json={"queries": queries})
            batch_resp.raise_for_status()
            batch_data = batch_resp.json()
    except Exception:
        return [], len(deps)

    results = batch_data.get("results", [])
    dep_vulns: list[tuple[DependencySpec, str]] = []
    unique_vuln_ids: list[str] = []
    seen_ids: set[str] = set()

    for dep, res in zip(deps, results):
        vulns = res.get("vulns", []) if isinstance(res, dict) else []
        if not vulns:
            continue
        # Lấy tối đa 2 mã lỗ hổng mới nhất cho mỗi thư viện để tránh spam
        for v in vulns[:2]:
            vid = str(v.get("id", "")).strip()
            if not vid:
                continue
            dep_vulns.append((dep, vid))
            if vid not in seen_ids and len(unique_vuln_ids) < MAX_VULN_DETAILS:
                seen_ids.add(vid)
                unique_vuln_ids.append(vid)

    if not dep_vulns:
        return [], len(deps)

    # Bước 2: Tự gọi song song GET /v1/vulns/{id} để lấy mức độ, mô tả & phiên bản đã vá
    details_map: dict[str, dict] = {}

    def _fetch_detail(vid: str) -> tuple[str, dict]:
        with httpx.Client(timeout=min(6.0, timeout_s)) as client:
            r = client.get(f"{OSV_VULN_URL}/{vid}")
            r.raise_for_status()
            return vid, r.json()

    with ThreadPoolExecutor(max_workers=min(6, max(1, len(unique_vuln_ids)))) as pool:
        futs = [pool.submit(_fetch_detail, vid) for vid in unique_vuln_ids]
        for fut in as_completed(futs):
            try:
                vid, detail = fut.result()
                details_map[vid] = detail
            except Exception:
                continue

    findings: list[ReviewFinding] = []
    for idx, (dep, vid) in enumerate(dep_vulns, start=1):
        detail = details_map.get(vid, {})
        cve_code = _pick_display_cve(detail, vid)
        severity = _map_osv_severity(detail)
        fixed_ver = _extract_fixed_version(detail, dep.name)
        summary = str(detail.get("summary") or detail.get("details") or "").strip()
        summary = re.sub(r"\s+", " ", summary)[:220]
        osv_link = f"https://osv.dev/vulnerability/{vid}"

        explanation = (
            f"Thư viện `{dep.name}` ({dep.ecosystem}) phiên bản `{dep.version}` dính lỗ hổng **{cve_code}**"
            + (f": {summary}" if summary else ".")
            + f" Chi tiết: {osv_link}"
        )
        patch = (
            f"Nâng cấp `{dep.name}` từ `{dep.version}` lên phiên bản an toàn `>= {fixed_ver}`."
            if fixed_ver
            else f"Kiểm tra bản vá mới nhất cho `{dep.name}` tại {osv_link} và nâng cấp gói."
        )

        findings.append(
            ReviewFinding(
                id=f"cve-{idx}",
                file=dep.file,
                line=dep.line,
                severity=severity,  # type: ignore[arg-type]
                category="security",
                source="static",
                rule_id="DEP-CVE",
                title=f"Thư viện `{dep.name}@{dep.version}` dính lỗ hổng {cve_code}",
                evidence=dep.evidence,
                explanation=explanation[:400],
                suggested_patch=patch[:300],
                verified=True,
            )
        )

    return findings, len(deps)
