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
import os
from io import StringIO
from flask import Response
from vulcanus.restful.response import BaseResponse
from vulcanus.restful.resp.state import SUCCEED
from diana.database.dao.result_dao import ResultDao
from diana.utils.schema.result import (
    QueryCheckResultHostSchema,
    QueryCheckResultListSchema,
    CheckResultConfirmSchema,
    QueryResultDomainCountSchema,
)


class QueryCheckResultHost(BaseResponse):
    """
    Interface for get check result.
    Restful API: GET
    """

    @BaseResponse.handle(schema=QueryCheckResultHostSchema, proxy=ResultDao)
    def get(self, callback: ResultDao, **params):
        """
            Get check result by alert id
        Returns:
            Response:
                {"code": int,
                "msg": "string",
                "result": {
                    1: {    // the key is host id
                        "host_ip": "ip address",
                        "host_name": "string",
                        "is_root": false
                        "host_check_result":[{
                                "is_root": boolean,
                                "label": "string",
                                "metric_name": "string",
                                "time": time
                            }
                        ...
                        ]}}}
        """
        status_code, result = callback.query_result_host(params)
        return self.response(code=status_code, data=result)


class QueryCheckResultList(BaseResponse):
    """
    Interface for get check result list.
    Restful API: GET
    """

    @BaseResponse.handle(schema=QueryCheckResultListSchema, proxy=ResultDao)
    def get(self, callback: ResultDao, **params):
        """
        get check result list from database
        """
        status_code, result = callback.query_result_list(params)
        return self.response(code=status_code, data=result)


class QueryResultTotalCount(BaseResponse):
    """
    Interface for get number of alerts
    Restful API: GET
    """

    @BaseResponse.handle(proxy=ResultDao)
    def get(self, callback: ResultDao, **params):
        """
        get number of alerts from database
        """
        status_code, result = callback.query_result_total_count(params)
        return self.response(code=status_code, data=result)


class ConfirmCheckResult(BaseResponse):
    """
    Interface for confirm check result
    Restful API: POST
    """

    @BaseResponse.handle(schema=CheckResultConfirmSchema, proxy=ResultDao)
    def post(self, callback: ResultDao, **params):
        """
        confirm check result, modify confirmed value to True
        """
        return self.response(code=callback.confirm_check_result(params))


class QueryDomainResultCount(BaseResponse):
    """
    Interface for get number of domain check result
    Restful API: GET
    """

    @BaseResponse.handle(schema=QueryResultDomainCountSchema, proxy=ResultDao)
    def get(self, callback: ResultDao, **params):
        status_code, result = callback.count_domain_check_result(params)
        return self.response(code=status_code, data=result)


class DownloadAlertReport(BaseResponse):
    """
    Interface for download alert report
    """

    @staticmethod
    def _str_iterator(input_str, chunk_size=1024):
        string_io = StringIO(input_str)
        while True:
            chunk = string_io.read(chunk_size)
            if not chunk:
                break
            yield chunk

    def _file_stream(self, content, alert_id):
        if not alert_id:
            alert_id = "Not-Content"
        response = Response(self._str_iterator(content))
        response.headers["Content-Type"] = "application/octet-stream"
        response.headers["Content-Disposition"] = f'attachment; filename="{alert_id}.txt"'
        return response

    @staticmethod
    def _beautify_stream_content(hosts: dict, domain: dict) -> str:
        if not domain or not hosts.get("result"):
            return "No domain or host information available"

        stream_content = f"""
        Alert ID: {domain.get('alert_id')}
        Alert Name: {domain.get('alert_name')}
        Domain: {domain.get('domain')}
        Workflow ID: {domain.get('workflow_id')}
        Workflow Name: {domain.get('workflow_name')}
        Host Num: {domain.get('host_num')}
        Level: {domain.get('level')}
        Confirmed: {domain.get('confirmed')}
        """
        for host_id, host in hosts.get("result", dict()).items():
            _host = f"""
            Host ID: {host_id}
            Host Name: {host['host_name']}
            Is Root: {host['is_root']}
            Host Check:

            """
            check_result = ""
            for host_check in host.get("host_check_result", list()):
                check_result += (
                    f"""
                Label: {host_check['metric_label']}
                Metric Name: {host_check['metric_name']}
                Time: {host_check['time']}

                """
                    + os.linesep
                )
            stream_content += _host + check_result
        return stream_content

    @BaseResponse.handle(schema=QueryCheckResultHostSchema, proxy=ResultDao)
    def get(self, callback: ResultDao, **params):
        """
        Get file stream
        """

        host_status, hosts = callback.query_result_host(params)
        # align with the domain branch below: any non-SUCCEED status (query error
        # or no host data) must return the error code instead of producing a report
        if host_status != SUCCEED:
            return self.response(code=host_status)

        domain_status, domain_info = callback.query_result_list(params)
        if domain_status != SUCCEED:
            return self.response(code=domain_status)

        stream_content = self._beautify_stream_content(hosts=hosts, domain=domain_info.get("result"))
        return self._file_stream(content=stream_content, alert_id=params.get("alert_id", ""))
