import sys
from pathlib import Path

parent_dir = str( Path( __file__).resolve().parent.parent )
if parent_dir not in sys.path:
  sys.path.append( parent_dir )

# print( sys.path )

from datetime import timedelta
from script_generater import _generate_script

import os
import re

file_dir = Path(__file__).resolve().parent

submit_command = [ 'qsub' ]
status_command = 'qstat -f -F json -x'.split()
cancel_command = 'qdel -Wforce'.split()

# def __init__( self ):
#   pass

# def get_submit_cmd( self ) -> str:
#   return self._submit_command
def get_submit_cmd() -> str:
  return submit_command

# def get_status_cmd( self ) -> str:
#   return self._status_command
def get_status_cmd() -> str:
  return status_command

# def get_cancel_cmd( self ) -> str:
#   return self._cancel_command
def get_cancel_cmd() -> str:
  return cancel_command

# def job_id_from_submit_output( output: str ):
#   return output.strip().split()[ -1 ]

# PBS Pro walltime format is "HH:MM:SS" (hours can exceed 24)
def time_formatting( d: timedelta ):
  return f"{ int( d.total_seconds() // 3600 ):02}:{(d.seconds // 60) % 60:02}:{d.seconds % 60:02}"

# PBS Pro job name: up to 236 printable, non-whitespace characters, starting with an alphanumeric character
def name_formatting( name ) -> str:
  name = re.sub( r'[^\x21-\x7e]', '_', str( name ) )
  if not name[ 0 ].isalnum():
    name = 'j' + name
  return name[ :236 ]

def generate_script( job_spec: dict ):
  ## In case job_spec need to correcting the format do it before render
  formatted_duration = None
  if type( job_spec['duration'] ) is timedelta:
    formatted_duration = time_formatting( job_spec['duration'] )
  elif type( job_spec['duration'] ) is str:
    formatted_duration = job_spec['duration']
  job_spec['formatted_duration'] = formatted_duration
  if job_spec.get( 'name' ):
    job_spec[ 'name' ] = name_formatting( job_spec[ 'name' ] )
  if job_spec[ 'cpu_cores_per_process' ] !=  None and job_spec[ 'process_per_node' ] != None:
    job_spec[ 'cores_per_node' ] = int( job_spec[ 'cpu_cores_per_process' ] ) * int( job_spec[ 'process_per_node' ] )
  elif job_spec[ 'cpu_cores_per_process' ] == None:
    job_spec[ 'cores_per_node' ] = job_spec[ 'process_per_node' ]
  elif job_spec[ 'process_per_node' ] == None:
    job_spec[ 'cores_per_node' ] = job_spec[ 'cpu_cores_per_process' ]
  return _generate_script( file_dir, 'pbspro.jinja', job_spec )

# response from submit is only the job ID, e.g. "1234.pbs-server" ( array job: "1234[].pbs-server" )
def get_job_id_from_submit( response ):
  return response.strip().split()[ -1 ]

_job_id_pattern = re.compile( r'^\d+(\[\d*\])?(\.\S+)?$' )

def is_submitted( response ) -> bool:
  if not response or not response.strip():
    return False
  # qsub prints only the job ID; check the last line in case other messages (e.g. warnings) precede it
  last_line = response.strip().splitlines()[ -1 ].strip()
  return _job_id_pattern.match( last_line ) is not None