'use strict';
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module');

function projectAt(dir) {
  const manifest=path.join(dir,'package.json');
  if (!fs.existsSync(manifest)) return null;
  if (JSON.parse(fs.readFileSync(manifest,'utf8')).name!=='lonelysail') return null;
  return {root:dir,require:createRequire(manifest)};
}

function locateRuntime(scriptDir) {
  const explicit=process.env.LS_RUNTIME_ROOT;
  if (explicit) {
    const found=projectAt(path.resolve(explicit));
    if (!found) throw Error('LS_RUNTIME_ROOT must be a LonelySail project root containing package.json');
    return found;
  }
  for (const start of [process.cwd(),scriptDir]) {
    for (let dir=path.resolve(start);;dir=path.dirname(dir)) {
      const found=projectAt(dir);
      if (found) return found;
      if (path.dirname(dir)===dir) break;
    }
  }
  throw Error('Run from a LonelySail checkout or set LS_RUNTIME_ROOT to one with the project dependencies installed');
}

function browserOptions() {
  const executablePath=process.env.CHROMIUM;
  return {
    ...(executablePath?{executablePath:path.resolve(executablePath)}:{}),
    headless:true,
    args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']
  };
}

module.exports={locateRuntime,browserOptions};
