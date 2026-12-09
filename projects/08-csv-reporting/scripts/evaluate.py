"""Đối chiếu API thật với Decimal độc lập trên CSV hư cấu; không phải benchmark doanh nghiệp."""

import argparse
import csv
import http.cookiejar
import io
import json
import time
import urllib.request
import uuid
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8017')
    args = parser.parse_args()
    address = urlsplit(args.base_url)
    if address.scheme != 'http' or address.hostname not in {'127.0.0.1', 'localhost'} or address.path not in {'', '/'} or address.username or address.query or address.fragment:
        parser.error('Chỉ kiểm API local qua HTTP loopback.')
    client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(path, data=None):
        request = urllib.request.Request(args.base_url.rstrip('/')+path, data=None if data is None else json.dumps(data).encode(), headers={'Content-Type':'application/json'})
        with client.open(request, timeout=15) as response:
            return json.load(response)

    cases = []
    for name in ['sales', 'data-quality']:
        source = list(csv.DictReader(io.StringIO((ROOT/f'backend/data/samples/{name}.csv').read_text())))
        dataset = call('/api/samples/'+name, {})['dataset']
        filters = [] if name == 'sales' else [{'column':'channel','operator':'eq','value':'Website'},{'column':'category','operator':'eq','value':'Sách'}]
        query = {'metric':'sum','value_column':'amount','group_by':'category','invalid_policy':'reject','filters':filters}
        expected_rows = [r for r in source if all(r[f['column']] == f['value'] for f in filters)]
        expected = sum((Decimal(r['amount']) for r in expected_rows), Decimal(0))
        result = call(f"/api/datasets/{dataset['id']}/analyses", query)['analysis']
        assert Decimal(result['result']['overall']['display']) == expected
        assert result['result']['used_rows'] == len(expected_rows)
        evidence_count = 0
        for group in result['result']['groups']:
            evidence = call(f"/api/analyses/{result['id']}/evidence?scope=group&group_id={group['id']}")
            assert evidence['total'] == len(group['records'])
            expected_group = sum((Decimal(row['cells'][4 if name == 'sales' else 3]) for row in evidence['rows']), Decimal(0))
            assert expected_group == Decimal(group['value']['display'])
            evidence_count += evidence['total']
        assert evidence_count == len(expected_rows)
        command = {'request_id':uuid.uuid4().hex,'provider':'template'}
        ack = call(f"/api/analyses/{result['id']}/notes", command)
        deadline = time.monotonic()+10
        while time.monotonic() < deadline:
            detail = call('/api/analyses/'+result['id'])
            note = next(n for n in detail['notes'] if n['id']==ack['note']['id'])
            if note['status'] not in {'queued','running'}:
                break
            time.sleep(.05)
        assert note['status']=='ready'
        assert set(note['selected_fact_ids']) <= {f['id'] for f in result['result']['facts']}
        retry = call(f"/api/analyses/{result['id']}/notes", command)
        assert retry['duplicate'] and retry['note']['id']==note['id']
        cases.append({'sample':name,'source_rows':len(source),'used_rows':len(expected_rows),'expected_sum':str(expected),'actual_sum':result['result']['overall']['display'],'exact':result['result']['overall']['exact'],'groups_checked':len(result['result']['groups']),'evidence_rows_checked':evidence_count,'note_provider':'template','idempotent_replay':True})
    capabilities = call('/api/workspace')['ollama']
    report = {'scope':'Hai CSV hư cấu, API Go/SQLite thật đối chiếu Python Decimal; không đo suy luận LLM','ollama':capabilities,'ollama_real_inference_verified':False,'cases':cases}
    path = ROOT/'backend/runtime/evaluation-report.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
