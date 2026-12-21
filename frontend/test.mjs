import {spawnSync} from 'node:child_process'
import {existsSync} from 'node:fs'

const win=process.platform==='win32'
const venv=win?'../.venv/Scripts/python.exe':'../.venv/bin/python'
const python=existsSync(venv)?venv:win?'python':'python3'
const run=spawnSync(python,['../tarayici_testleri.py',...process.argv.slice(2)],{stdio:'inherit'})
if(run.error)throw run.error
process.exitCode=run.status??1
