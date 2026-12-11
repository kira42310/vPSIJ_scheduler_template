import functools
import importlib
import importlib.util
import re
import subprocess
from datetime import timedelta
from pathlib import Path

import jinja2
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_ROOT = REPO_ROOT / "sche_template"
WORKING_SCHEDULERS = ["slurm", "pjsub"]


def load_scheduler(name: str):
  """Load sche_template/<name>/<name>.py as a fresh module."""
  path = TEMPLATE_ROOT / name / f"{name}.py"
  spec = importlib.util.spec_from_file_location(f"sched_{name}", path)
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module


def assert_valid_bash(script: str):
  result = subprocess.run(["bash", "-n"], input=script, text=True, capture_output=True)
  assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("name", WORKING_SCHEDULERS)
@pytest.mark.parametrize("spec_fixture", ["minimal_spec", "full_spec"])
def test_generate_script_is_valid_bash(name, spec_fixture, request):
  script = load_scheduler(name).generate_script(request.getfixturevalue(spec_fixture))
  assert script.startswith("#!/bin/bash")
  assert "/bin/echo" in script
  assert_valid_bash(script)


@pytest.mark.parametrize("name", WORKING_SCHEDULERS)
def test_template_uses_only_defined_variables(name, full_spec, monkeypatch):
  # full_spec defines every supported key, so any undefined name is a template typo.
  sched = load_scheduler(name)
  # The scheduler module puts sche_template/ on sys.path, so this is the renderer it uses.
  script_generater = importlib.import_module("script_generater")
  monkeypatch.setattr(
    script_generater, "Environment",
    functools.partial(jinja2.Environment, undefined=jinja2.StrictUndefined),
  )
  assert_valid_bash(sched.generate_script(full_spec))


@pytest.mark.parametrize("name", WORKING_SCHEDULERS + ["pbspro"])
def test_command_getters_return_lists(name):
  sched = load_scheduler(name)
  for getter in (sched.get_submit_cmd, sched.get_status_cmd, sched.get_cancel_cmd):
    cmd = getter()
    assert isinstance(cmd, list) and cmd


@pytest.mark.parametrize("name, expected_lines", [
  ("slurm", [
    '#SBATCH --job-name="test-job"',
    '#SBATCH --chdir="/tmp/work"',
    '#SBATCH --partition="debug"',
    "#SBATCH --exclusive",
    "#SBATCH --nodes=2",
    "#SBATCH --ntasks=8",
    "#SBATCH --ntasks-per-node=4",
    "#SBATCH --cpus-per-task=2",
    "#SBATCH --mem=4G",
    "#SBATCH --time=1-02:03:04",
    '#SBATCH --account="acct"',
    '#SBATCH --reservation="resv"',
    "#SBATCH --gres=gpu:1",
    "#SBATCH --requeue",
    "export DATA_DIR=/remote/base/data/",
    "export GRPC_SERVER=localhost:50051",
    "export SECURE_CHANNEL=True",
    "export FOO=bar",
    "module load foo",
    "echo done",
    'ssh user@host "$gRPC_DIR/vpsij-updater $GRPC_SERVER $SECURE_CHANNEL 4"',
  ]),
  ("pjsub", [
    '#PJM --name="test-job"',
    '#PJM -L "elapse=26:03:04"',
    '#PJM -L "rscgrp=debug"',
    '#PJM --mpi "proc=8"',
    '#PJM --mpi "max-proc-per-node=4"',
    "#PJM -g acct",
    "#PJM --gres gpu:1",
    "#PJM --requeue",
    "export OMP_NUM_THREADS=2",
    "export GRPC_SERVER=localhost:50051",
    "export FOO=bar",
    "module load foo",
    "echo done",
  ]),
])
def test_full_spec_directives(name, expected_lines, full_spec):
  script = load_scheduler(name).generate_script(full_spec)
  missing = [line for line in expected_lines if line not in script]
  assert not missing, f"missing lines: {missing}"
  assert re.search(r"^/bin/echo\s+hello world\s*$", script, re.M)


# --- slurm ---

def test_slurm_time_formatting():
  slurm = load_scheduler("slurm")
  assert slurm.time_formatting(timedelta(hours=1, minutes=2, seconds=3)) == "0-01:02:03"
  assert slurm.time_formatting(timedelta(days=2, seconds=59)) == "2-00:00:59"


def test_slurm_submit_response():
  slurm = load_scheduler("slurm")
  resp = "Submitted batch job 638725"
  assert slurm.is_submitted(resp)
  assert slurm.get_job_id_from_submit(resp) == "638725"
  assert not slurm.is_submitted("sbatch: error: invalid partition")


# --- pjsub ---

def test_pjsub_time_formatting():
  pjsub = load_scheduler("pjsub")
  assert pjsub.time_formatting(timedelta(days=1, hours=1, minutes=2, seconds=3)) == "25:02:03"


def test_pjsub_submit_response():
  pjsub = load_scheduler("pjsub")
  resp = "[INFO] PJM 0000 pjsub Job 49810450 submitted."
  assert pjsub.is_submitted(resp)
  assert pjsub.get_job_id_from_submit(resp) == "49810450"


# --- pbspro (work in progress: template is broken, so marked xfail) ---
# strict=True: once pbspro is fixed this XPASSes and fails CI, so remove the marker then.

@pytest.mark.xfail(reason="pbspro template is not finished yet (commit 48e1b9a: not test yet)", strict=True)
def test_pbspro_generate_script(full_spec):
  script = load_scheduler("pbspro").generate_script(full_spec)
  assert "#PBS -N" in script
  assert_valid_bash(script)


def test_init_sh_syntax():
  subprocess.run(["bash", "-n", str(REPO_ROOT / "init.sh")], check=True)
