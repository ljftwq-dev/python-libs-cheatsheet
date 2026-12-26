# -*- coding: utf-8 -*-
"""把"自包含"的示例代码真的跑一遍（需要本机装了 NumPy / pandas / scikit-learn / PyTorch）。

默认不跑：CI 里没有这四个库，日常 pytest 也不该为它多花时间。想跑时：

    CHEATSHEET_RUN_EXAMPLES=1 python -m pytest -q tests/test_examples_run.py

自包含 = 除了库的命名空间（np / pd / torch / nn / optim / plt，以及 scikit-learn 里的类和函数）
之外不依赖别的变量。依赖 df / X / model 这类上下文变量的示例没法自动验证，会跳过并列出缺的名字。
"""
import ast
import builtins
import importlib
import os
import threading

import pytest

import build_html

TIMEOUT = 8  # 单条示例的秒数上限
NEEDS_DATA = ("fetch_", "SummaryWriter", "read_csv", "read_excel", "read_json")  # 要联网下载或读真实文件


def free_names(code):
    """示例里用到、但既不是内置名也不是片段自己绑定的名字。"""
    tree = ast.parse(code)
    bound = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))}
    bound |= {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    bound |= {a.arg for n in ast.walk(tree) if isinstance(n, ast.Lambda) for a in n.args.args}
    bound |= {(a.asname or a.name).split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    bound |= {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    return sorted(used - bound - set(dir(builtins)))


def lib_namespace():
    """示例里可以直接用的名字。缺库就抛 ImportError。"""
    import numpy as np
    import pandas as pd
    import sklearn
    import torch
    try:
        import matplotlib
        import matplotlib.pyplot as plt
        matplotlib.use("Agg")
    except ImportError:
        plt = None
    ns = {"np": np, "pd": pd, "sklearn": sklearn, "joblib": importlib.import_module("joblib"),
          "torch": torch, "plt": plt, "nn": torch.nn, "optim": torch.optim, "F": torch.nn.functional}
    # torch 示例里裸用的类
    for alias, path in {"Dataset": "torch.utils.data.Dataset", "DataLoader": "torch.utils.data.DataLoader",
                        "TensorDataset": "torch.utils.data.TensorDataset",
                        "WeightedRandomSampler": "torch.utils.data.WeightedRandomSampler",
                        "StepLR": "torch.optim.lr_scheduler.StepLR",
                        "CosineAnnealingLR": "torch.optim.lr_scheduler.CosineAnnealingLR",
                        "ReduceLROnPlateau": "torch.optim.lr_scheduler.ReduceLROnPlateau"}.items():
        mod, cls = path.rsplit(".", 1)
        ns[alias] = getattr(importlib.import_module(mod), cls)
    # scikit-learn 的示例都是裸用类名（StandardScaler、Ridge…），把各子模块的公开名字收进来
    for mod_name in ["utils", "preprocessing", "model_selection", "linear_model", "ensemble", "svm", "neighbors",
                     "naive_bayes", "neural_network", "cluster", "decomposition", "metrics", "pipeline", "datasets",
                     "feature_selection", "tree", "impute", "compose"]:
        try:
            mod = importlib.import_module(f"sklearn.{mod_name}")
        except ImportError:
            continue
        for name in dir(mod):
            if not name.startswith("_") and name not in ns:
                obj = getattr(mod, name)
                if getattr(obj, "__module__", "").startswith("sklearn"):
                    ns[name] = obj
    return ns


def run(code, ns):
    """执行一条示例，返回 ("ok", None) 或 ("error", 信息) / ("timeout", None)。"""
    result = {}

    def target():
        try:
            exec(compile(code, "<example>", "exec"), dict(ns))
            result["status"] = "ok"
        except BaseException as exc:  # 示例什么都可能抛
            result["status"], result["detail"] = "error", f"{type(exc).__name__}: {exc}"

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(TIMEOUT)
    if t.is_alive():
        return "timeout", f"超过 {TIMEOUT} 秒"
    return result["status"], result.get("detail")


def cases(ns):
    for lib_id, _name, data, _n in build_html.collect()[0]:
        for _sec, entries in data:
            for name, _sig, _desc, code, _out in entries:
                missing = [f for f in free_names(code) if f not in ns]
                data_dep = [k for k in NEEDS_DATA if k in code]
                if missing:
                    yield pytest.param(lib_id, name, code, id=f"{lib_id}:{name}",
                                       marks=pytest.mark.skip(reason="依赖上下文变量: " + ", ".join(missing)))
                elif data_dep:
                    yield pytest.param(lib_id, name, code, id=f"{lib_id}:{name}",
                                       marks=pytest.mark.skip(reason="要联网或读真实文件: " + ", ".join(data_dep)))
                else:
                    yield pytest.param(lib_id, name, code, id=f"{lib_id}:{name}")


ENABLED = os.environ.get("CHEATSHEET_RUN_EXAMPLES") == "1"
if ENABLED:
    try:
        NS = lib_namespace()
        CASES = list(cases(NS))
    except ImportError as exc:
        pytest.skip(f"缺库，跑不了示例: {exc}", allow_module_level=True)

    @pytest.fixture(scope="module")
    def ns():
        return NS

    @pytest.mark.parametrize("lib_id,name,code", CASES)
    def test_example_runs(tmp_path, monkeypatch, ns, lib_id, name, code):
        """自包含的示例必须能原样执行（不比对输出文字，版本不同打印格式会变）。"""
        monkeypatch.chdir(tmp_path)  # 写文件的示例落在临时目录
        status, detail = run(code, ns)
        if "torch" in ns:  # 有的示例会改全局默认 dtype，跑完恢复，免得影响后面的示例
            ns["torch"].set_default_dtype(ns["torch"].float32)
        assert status == "ok", f"{lib_id} / {name}: {code!r} -> {detail}"
else:
    @pytest.mark.skip(reason="设 CHEATSHEET_RUN_EXAMPLES=1 才跑示例代码（需要装四个库）")
    def test_examples_run_is_opt_in():
        """默认不跑：这里只占个位，提醒有这个开关。"""
