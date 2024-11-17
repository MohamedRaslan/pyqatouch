import typing
import urllib

import pytest
from jsonschema import validate
from tests.utils import print_response

from pyqatouch import QATouch


class TestProjects:
    @pytest.mark.dependency(name="ProjectsList")
    def test_get_projects_list(self, qatouch_client: QATouch) -> typing.Any:
        """Get my QA Touch projects list"""
        res = qatouch_client.projects.get_list()
        schema = {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "data": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "project_name": {"type": "string"},
                            "project_key": {"type": "string"},
                        },
                        "required": ["project_name", "project_key"],
                    },
                    "minItems": 1,
                },
            },
            "required": ["success", "data"],
        }

        print_response(res)
        validate(instance=res.json(), schema=schema)
        assert str(res.request.url) == "https://api.qatouch.com/api/v1/getAllProjects"
        pytest.global_qatouch_project_key = next(
            filter(
                lambda project: project["project_name"] == pytest.global_qatouch_project_name,
                res.json()["data"],
            )
        )["project_key"]

    def test_get_projects_count(self, qatouch_client: QATouch) -> typing.Any:
        res = qatouch_client.projects.get_count()
        schema = {
            "type": "object",
            "required": ["count"],
            "properties": {"count": {"type": "integer", "minimum": 0}},
        }

        print_response(res)
        validate(instance=res.json(), schema=schema)
        assert str(res.request.url) == "https://api.qatouch.com/api/v1/count/allProjects"

    @pytest.mark.dependency(name="ProjectSummary", depends=["ProjectsList"])
    def test_get_a_valid_project_summary(self, qatouch_client: QATouch) -> typing.Any:
        project_key = str(pytest.global_qatouch_project_key)
        res = qatouch_client.projects.get_project_summary(project_key=project_key)
        schema = {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "project_name": {"type": "string"},
                "project_key": {"type": "string"},
                "testcase_count": {"type": "number", "minimum": 0},
                "testrun_count": {"type": "number", "minimum": 0},
                "defect_count": {"type": "number", "minimum": 0},
                "milestone_count": {"type": "number", "minimum": 0},
            },
            "required": [
                "message",
                "project_name",
                "project_key",
                "testcase_count",
                "testrun_count",
                "defect_count",
                "milestone_count",
            ],
        }
        print_response(res)
        validate(instance=res.json(), schema=schema)
        assert (
            str(res.request.url) == f"https://api.qatouch.com/api/v1/getAllProjects/{project_key}"
        )

    @pytest.mark.skip(reason="Can't delete the project dynamically after creation")
    def test_create_a_project(self, qatouch_client: QATouch) -> typing.Any:
        name = str(pytest.global_qatouch_project_name)
        res = qatouch_client.projects.create_new_project(name=name)
        schema = {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "data": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "project_name": {"type": "string"},
                            "project_url": {"type": "string"},
                            "project_desc": {"type": "string"},
                            "project_status": {"type": "string"},
                            "user_id": {"type": "number"},
                            "default_access_role": {"type": "number"},
                            "client_id": {"type": "number"},
                            "logo_ext": {"type": "string"},
                            "created_at": {
                                "type": "object",
                                "properties": {
                                    "date": {"type": "string"},
                                    "timezone_type": {"type": "number"},
                                    "timezone": {"type": "string"},
                                },
                                "required": ["date", "timezone_type", "timezone"],
                            },
                            "created_time": {
                                "type": "object",
                                "properties": {
                                    "date": {"type": "string"},
                                    "timezone_type": {"type": "number"},
                                    "timezone": {"type": "string"},
                                },
                                "required": ["date", "timezone_type", "timezone"],
                            },
                        },
                        "required": [
                            "project_name",
                            "project_url",
                            "project_desc",
                            "project_status",
                            "user_id",
                            "default_access_role",
                            "client_id",
                            "logo_ext",
                            "created_at",
                            "created_time",
                        ],
                    },
                    "maxItems": 1,
                    "minItems": 1,
                },
            },
            "required": ["success", "data"],
        }

        print_response(res)
        validate(instance=res.json(), schema=schema)
        assert (
            urllib.parse.unquote(str(res.request.url))
            == f"https://api.qatouch.com/api/v1/project?name={name}"
        )

        assert res.json()["data"][0]["project_name"] == name
