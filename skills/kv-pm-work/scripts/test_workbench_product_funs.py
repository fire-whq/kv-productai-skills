import importlib.util
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest import TestCase, main


MODULE_PATH = Path(__file__).with_name("workbench_server.py")
sys.path.insert(0, str(MODULE_PATH.parent))
SPEC = importlib.util.spec_from_file_location("workbench_server", MODULE_PATH)
workbench_server = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(workbench_server)


class FakeConnection:
    def commit(self):
        pass


class FakeProductFunsClient:
    functions_after_update = []

    def __init__(self, config, environment):
        self.config = config

    def platform_token(self):
        return "platform-token"

    def app_token(self):
        return "app-token"

    def detail(self, imei, token):
        functions = [{"funsCode": "SOS", "expireTime": "2099-01-01 00:00:00"}]
        if getattr(self, "updated", False):
            functions = self.functions_after_update
        return {
            "datacenter": "overseas",
            "detail": {"subscribeStatus": 1, "remainDays": 30, "productFunctionList": functions},
        }

    def update(self, imei, funs_code, operation, token):
        self.updated = True
        return {"code": 0}


class TimeoutProductFunsClient(FakeProductFunsClient):
    def detail(self, imei, token):
        raise TimeoutError("The read operation timed out")


class ReadTimeoutProductFunsClient(FakeProductFunsClient):
    def detail(self, imei, token):
        raise OSError("The read operation timed out")


class ProductFunsDeleteVerificationTests(TestCase):
    def setUp(self):
        self.original_client = workbench_server.ProductFunsClient
        self.original_config = workbench_server.product_funs_config
        self.original_connect = workbench_server.connect
        self.original_add_event = workbench_server.add_event
        workbench_server.ProductFunsClient = FakeProductFunsClient
        workbench_server.product_funs_config = lambda path: {"environments": {"test": "https://example.test"}}
        workbench_server.connect = lambda root: nullcontext(FakeConnection())
        workbench_server.add_event = lambda *args, **kwargs: None
        self.handler = object.__new__(workbench_server.WorkbenchHandler)
        self.handler.root = Path(".")

    def tearDown(self):
        workbench_server.ProductFunsClient = self.original_client
        workbench_server.product_funs_config = self.original_config
        workbench_server.connect = self.original_connect
        workbench_server.add_event = self.original_add_event

    def result_for(self, functions_after_update):
        FakeProductFunsClient.functions_after_update = functions_after_update
        return self.handler.product_funs_result({
            "imeis": "123456789012345",
            "environment": "test",
            "funs_code": "SOS",
            "service_type": "1",
            "operation": "delete",
        })["items"][0]

    def test_delete_succeeds_when_post_update_lookup_has_no_target_function(self):
        item = self.result_for([])
        self.assertEqual(item["status"], "success")
        self.assertFalse(item["expired"])
        self.assertEqual(item["reason"], "删除接口成功，已回查确认目标功能不存在")

    def test_delete_fails_when_post_update_lookup_still_has_target_function(self):
        item = self.result_for([{"funsCode": "SOS", "expireTime": "2099-01-01 00:00:00"}])
        self.assertEqual(item["status"], "failed")
        self.assertEqual(item["reason"], "回查仍存在目标功能编码")

    def test_timeout_for_one_device_is_recorded_without_aborting_the_batch(self):
        workbench_server.ProductFunsClient = TimeoutProductFunsClient
        result = self.handler.product_funs_result({
            "imeis": "123456789012345",
            "environment": "test",
            "funs_code": "SOS",
            "service_type": "1",
            "operation": "delete",
        })
        self.assertEqual(result["summary"], {"total": 1, "success": 0, "failed": 1, "expired": 0, "duplicates": 0})
        self.assertEqual(result["items"][0]["reason"], "读取平台数据超时，请稍后重试")

    def test_read_timeout_for_one_device_is_recorded_without_aborting_the_batch(self):
        workbench_server.ProductFunsClient = ReadTimeoutProductFunsClient
        result = self.handler.product_funs_result({
            "imeis": "123456789012345",
            "environment": "test",
            "funs_code": "SOS",
            "service_type": "1",
            "operation": "delete",
        })
        self.assertEqual(result["summary"], {"total": 1, "success": 0, "failed": 1, "expired": 0, "duplicates": 0})
        self.assertEqual(result["items"][0]["reason"], "读取平台数据超时，请稍后重试")


if __name__ == "__main__":
    main()
