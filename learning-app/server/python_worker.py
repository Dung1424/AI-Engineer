"""Chạy bài học trong bản sao thực hành; không phải sandbox bảo mật của hệ điều hành."""

import ast
import importlib.util
import json
import os
from pathlib import Path
import runpy
import shlex
import sqlite3
import sys
import traceback


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_exercise(stage, target):
    checker = load_module(stage / "check_exercises.py", "learning_checker")
    number = target.relative_to(stage).parts[0][:2]
    student = load_module(target, "student_submission")
    if stage.name.startswith("02-"):
        cases = checker.MODULES[number][1]
        matched = [case for case in cases if case[1] == target.name]
        if len(matched) != 1:
            raise ValueError("File này chưa có bộ kiểm bài riêng.")
        getattr(checker, matched[0][2])(student)
    else:
        getattr(checker, "check_" + number)(student)
    print("ĐẠT | Bài làm vượt qua các trường hợp kiểm tra của file này.")
    print("Kết quả kiểm code không tự đánh dấu bạn đã hiểu bài lý thuyết.")


def run_sql(code):
    with sqlite3.connect(":memory:") as connection:
        statement = ""
        for char in code + ";":
            statement += char
            if char == ";" and sqlite3.complete_statement(statement):
                if statement.strip("; \n\t"):
                    cursor = connection.execute(statement)
                    if cursor.description:
                        columns = [item[0] for item in cursor.description]
                        rows = cursor.fetchmany(101)
                        print(json.dumps({"columns": columns, "rows": rows[:100]}, ensure_ascii=False, default=str))
                        if len(rows) > 100:
                            print("Chỉ hiển thị 100 dòng đầu.")
                    else:
                        print("Đã thực hiện câu lệnh SQL.")
                statement = ""
        if statement.strip("; \n\t"):
            raise ValueError("Câu lệnh SQL chưa kết thúc hợp lệ.")


def main():
    request = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    stage = Path(request["stage"])
    target = Path(request["target"])
    sys.path[:0] = [str(target.parent), str(stage / "project/src"), str(stage / "backend/src"), str(stage)]
    os.chdir(stage)
    sys.argv = [str(target), *shlex.split(request.get("arguments", ""))]
    if request["language"] == "sql":
        run_sql(target.read_text(encoding="utf-8"))
        return 0
    def save_plots(*_args, **_kwargs):
        plt = sys.modules.get("matplotlib.pyplot")
        if plt is None:
            return
        folder = stage / "outputs/lab-plots"
        for index in plt.get_fignums():
            folder.mkdir(parents=True, exist_ok=True)
            plt.figure(index).savefig(folder / f"figure-{index}.png", bbox_inches="tight")
        plt.close("all")
    if "matplotlib" in target.read_text(encoding="utf-8"):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.show = save_plots
    try:
        if request["mode"] == "check":
            check_exercise(stage, target)
        elif request.get("snippet"):
            tree = ast.parse(target.read_text(encoding="utf-8"), filename=str(target))
            scope = {"__name__": "__main__", "__file__": str(target)}
            if tree.body and isinstance(tree.body[-1], ast.Expr):
                expression = tree.body.pop()
                exec(compile(tree, str(target), "exec"), scope)
                result = eval(compile(ast.Expression(expression.value), str(target), "eval"), scope)
                if result is not None:
                    print(repr(result))
            else:
                exec(compile(tree, str(target), "exec"), scope)
        else:
            runpy.run_path(str(target), run_name="__main__")
    finally:
        save_plots()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except NotImplementedError as error:
        print("CHƯA XONG |", error, file=sys.stderr)
        raise SystemExit(1)
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
