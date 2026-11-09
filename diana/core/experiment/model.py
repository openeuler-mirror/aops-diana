#!/usr/bin/python3
# ******************************************************************************
# Copyright (c) Huawei Technologies Co., Ltd. 2022-2022. All rights reserved.
# licensed under the Mulan PSL v2.
# You can use this software according to the terms and conditions of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#     http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN 'AS IS' BASIS, WITHOUT WARRANTIES OF ANY KIND, EITHER EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT, MERCHANTABILITY OR FIT FOR A PARTICULAR
# PURPOSE.
# See the Mulan PSL v2 for more details.
# ******************************************************************************/
"""
Time:
Author:
Description:
"""
import functools
from importlib import import_module

from vulcanus.log.log import LOGGER


@functools.lru_cache()
def _build_model(model_id: str, model_path: str, algo_path: str) -> object:
    # diana.core.experiment.algorithm.diag.Diag
    # module_path: diana.core.experiment.algorithm.diag
    # param_name: Diag
    [module_path, param] = algo_path.rsplit('.', 1)
    module = import_module(module_path)
    # get algorithm class and instantiate it
    model = module.__dict__[param]()
    if model_path:
        model.load(model_path)
    LOGGER.debug(f"load model {model_id} succeed")
    return model


def load_model(model_id: str, model_path: str, algo_path: str) -> object:
    """Load a model, memoizing only successful loads.

    ``_build_model`` is wrapped by ``functools.lru_cache``, which stores a value only
    when it is returned normally. A failure raises instead of returning, so it is not
    cached and a later call can retry rather than being stuck with a cached failure.
    """
    try:
        return _build_model(model_id, model_path, algo_path)
    except (ImportError, TypeError, KeyError, ValueError, AttributeError) as error:
        LOGGER.error(error)
        LOGGER.error(f"load model {model_id} fail")
        return None
