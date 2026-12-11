from datetime import timedelta

import pytest


@pytest.fixture
def minimal_spec():
  return {
    "duration": None,
    "cpu_cores_per_process": None,
    "process_per_node": None,
    "grpc_server": "localhost:50051",
    "secure_channel": "False",
    "executable": "/bin/echo",
  }


@pytest.fixture
def full_spec():
  return {
    "name": "test-job",
    "directory": "/tmp/work",
    "queue_name": "debug",
    "exclusive_node_use": True,
    "node_count": 2,
    "process_count": 8,
    "process_per_node": 4,
    "cpu_cores_per_process": 2,
    "memory": "4G",
    "duration": timedelta(days=1, hours=2, minutes=3, seconds=4),
    "billing_account": "acct",
    "reservation_id": "resv",
    "custom_key_value": {"--gres": "gpu:1"},
    "custom_value": ["--requeue"],
    "remote_dir_base": "/remote/base",
    "grpc_server": "localhost:50051",
    "secure_channel": "True",
    "environments": {"FOO": "bar"},
    "updater_ssh_user_address": "user@host",
    "pre_execution": ["module load foo"],
    "executable": "/bin/echo",
    "arguments": "hello world",
    "post_execution": ["echo done"],
  }
