const { app, BrowserWindow, Tray, Menu, dialog, nativeImage, shell, ipcMain } = require('electron');
const path = require('node:path'); const fs = require('node:fs'); const os = require('node:os'); const http = require('node:http'); const https = require('node:https'); const { spawn, spawnSync } = require('node:child_process'); const crypto = require('node:crypto');
let mainWindow, splashWindow, tray, backendProcess, quitting = false;
let backendRestartTimer=null, backendRestartCount=0, intentionalBackendStop=false, backendStartedAt=0;
const BACKEND_RESTART_LIMIT=5; const BACKEND_RESTART_WINDOW_MS=10*60*1000;
const logDir = path.join(app.getPath('userData'), 'logs');
function log(level, message, extra=''){ try{fs.mkdirSync(logDir,{recursive:true});const file=path.join(logDir,`desktop-${new Date().toISOString().slice(0,10)}.log`);if(fs.existsSync(file)&&fs.statSync(file).size>3*1024*1024){const rotated=file+'.1';try{fs.unlinkSync(rotated)}catch{};fs.renameSync(file,rotated);}fs.appendFileSync(file,`${new Date().toISOString()} [${level}] ${String(message).replace(/[\r\n]/g,' ')} ${String(extra).replace(/[\r\n]/g,' ')}\n`,'utf8');}catch{} }
function logTail(limit=250){try{if(!fs.existsSync(logDir))return 'Логи ещё не созданы. Записи появятся после запуска приложения или Backend.';const files=fs.readdirSync(logDir).filter(f=>f.endsWith('.log')).sort();let lines=[];for(const f of files)lines=lines.concat(fs.readFileSync(path.join(logDir,f),'utf8').split(/\r?\n/).filter(Boolean));if(!lines.length)return 'Файлы журналов существуют, но пока не содержат записей.';return lines.slice(-limit).join('\n');}catch(e){return `Не удалось прочитать журнал: ${e.message}`;}}
const isDev = !app.isPackaged;
const configPath = path.join(app.getPath('userData'), 'desktop-settings.json');
const dataDir = path.join(app.getPath('userData'), 'data');
const defaultConfig = { mode: 'local', apiBase: 'http://127.0.0.1:8000/api/v1', remoteApiBase: '', minimizeToTray: true, launchAtLogin: false, pythonPath: '', dbPath: path.join(dataDir, 'bookstore.db'), setupComplete: false, autoBackup: true, backupRetention: 10, autoRestartBackend: true, useWindowsService: false, updateManifestUrl: '' };
function config(){ try { return { ...defaultConfig, ...JSON.parse(fs.readFileSync(configPath, 'utf8')) }; } catch { return { ...defaultConfig }; } }
function saveConfig(c){ fs.mkdirSync(path.dirname(configPath), {recursive:true}); const merged={...defaultConfig,...c}; if(!merged.secretKey) merged.secretKey=crypto.randomBytes(48).toString('hex'); fs.writeFileSync(configPath, JSON.stringify(merged, null, 2)); log('INFO','Настройки сохранены'); }
function backendDir(){ return isDev ? path.join(__dirname, '../../backend') : path.join(process.resourcesPath, 'backend'); }
function pyEnvDir(){ return path.join(app.getPath('userData'), 'python-env'); }
function pythonExe(){ const c=config(); if(c.pythonPath) return c.pythonPath; const v=pyEnvDir(); return process.platform==='win32' ? path.join(v,'Scripts','python.exe') : path.join(v,'bin','python'); }
function bundledBackend(){ return process.platform==='win32' ? path.join(process.resourcesPath,'backend-runtime','bookstore-backend.exe') : path.join(process.resourcesPath,'backend-runtime','bookstore-backend'); }
function backupDir(){ return path.join(app.getPath('userData'),'backups'); }
function createBackup(label='auto'){ const c=config(); if(!fs.existsSync(c.dbPath)) return null; fs.mkdirSync(backupDir(),{recursive:true}); const stamp=new Date().toISOString().replace(/[:.]/g,'-'); const dest=path.join(backupDir(),`bookstore-${label}-${stamp}.db`); const py=fs.existsSync(pythonExe())?pythonExe():(c.pythonPath||'python'); const script='import sqlite3,sys; src=sqlite3.connect(sys.argv[1]); dst=sqlite3.connect(sys.argv[2]); src.backup(dst); dst.close(); src.close()'; const result=spawnSync(py,['-c',script,c.dbPath,dest],{encoding:'utf8',windowsHide:true,timeout:15000}); if(result.error||result.status!==0){try{fs.copyFileSync(c.dbPath,dest)}catch(e){throw new Error(result.error?.message||result.stderr||e.message)}} pruneBackups(); return dest; }
function pruneBackups(){ try{const limit=Math.max(1,Number(config().backupRetention)||10);const list=fs.readdirSync(backupDir()).filter(x=>x.endsWith('.db')).map(x=>({name:x,path:path.join(backupDir(),x),mtime:fs.statSync(path.join(backupDir(),x)).mtimeMs})).sort((a,b)=>b.mtime-a.mtime);for(const item of list.slice(limit))fs.unlinkSync(item.path);}catch{} }
function listBackups(){try{return fs.readdirSync(backupDir()).filter(x=>x.endsWith('.db')).map(x=>({name:x,path:path.join(backupDir(),x),mtime:fs.statSync(path.join(backupDir(),x)).mtimeMs,size:fs.statSync(path.join(backupDir(),x)).size})).sort((a,b)=>b.mtime-a.mtime);}catch{return []}}
function fetchJson(url){return new Promise((resolve,reject)=>{let u;try{u=new URL(url)}catch{return reject(new Error('Некорректный URL manifest'))}const client=u.protocol==='https:'?https:http;client.get(u,{timeout:6000,headers:{'User-Agent':'Bookstore-Desktop'}},res=>{if(res.statusCode>=300&&res.statusCode<400&&res.headers.location){res.resume();return resolve(fetchJson(res.headers.location))}let body='';res.on('data',d=>body+=d);res.on('end',()=>{if(res.statusCode<200||res.statusCode>=300)return reject(new Error(`HTTP ${res.statusCode}`));try{resolve(JSON.parse(body))}catch{reject(new Error('Manifest JSON не распознан'))}})}).on('timeout',function(){this.destroy(new Error('Тайм-аут'))}).on('error',reject)})}
function windowsCpuLoad(){if(process.platform!=='win32')return Math.round(os.loadavg()[0]/os.cpus().length*100);try{const r=spawnSync('powershell.exe',['-NoProfile','-NonInteractive','-Command','(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average'],{encoding:'utf8',windowsHide:true,timeout:4000});const n=Number(String(r.stdout||'').trim());return Number.isFinite(n)?Math.round(n):null;}catch{return null;}}
function diskData(target){try{const root=path.parse(target||app.getPath('userData')).root||app.getPath('userData');const st=fs.statfsSync(root);const total=st.blocks*st.bsize,free=st.bfree*st.bsize;return {root,totalGB:(total/1024**3).toFixed(1),freeGB:(free/1024**3).toFixed(1),usedGB:((total-free)/1024**3).toFixed(1),percent:total?Math.round((total-free)/total*100):0};}catch{return {root:null,totalGB:null,freeGB:null,usedGB:null,percent:null};}}
function monitorData(){const c=config(),dbExists=fs.existsSync(c.dbPath),backups=listBackups(),memTotal=os.totalmem(),memFree=os.freemem();let dbSize=0;if(dbExists)try{dbSize=(fs.statSync(c.dbPath).size/1024/1024).toFixed(2)}catch{}const pMem=process.memoryUsage();return {api:null,backend:{processRunning:!!backendProcess,pid:backendProcess?.pid||null,restartCount:backendRestartCount,service:serviceQuery(),autoRestart:c.autoRestartBackend!==false,port:8000,mode:c.mode},cpu:windowsCpuLoad(),platform:os.platform(),arch:os.arch(),cores:os.cpus().length,uptimeSeconds:os.uptime(),mem:{total:(memTotal/1024**3).toFixed(1),used:((memTotal-memFree)/1024**3).toFixed(1),percent:Math.round((memTotal-memFree)/memTotal*100)},process:{rssMB:(pMem.rss/1024/1024).toFixed(1),heapMB:(pMem.heapUsed/1024/1024).toFixed(1),uptimeSeconds:Math.round(process.uptime())},disk:diskData(c.dbPath),db:{exists:dbExists,path:c.dbPath,size:dbSize},backups:{count:backups.length,latest:backups.length?new Date(backups[0].mtime).toLocaleString():null},appVersion:app.getVersion(),electronVersion:process.versions.electron};}
function icon(){ const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" rx="14" fill="#172b3d"/><path d="M17 12h30v40H17z" fill="#f2e7d5"/><path d="M22 18h20M22 24h20M22 30h16" stroke="#b36c3c" stroke-width="3"/><path d="M17 12v40" stroke="#b36c3c" stroke-width="4"/></svg>`; return nativeImage.createFromDataURL('data:image/svg+xml;base64,'+Buffer.from(svg).toString('base64')); }
function endpoint(base, suffix){let normalized=String(base||'').replace(/\/+$/,'');if(!normalized)normalized='http://127.0.0.1:8000/api/v1';return normalized+suffix;}
function requestHealth(base, suffix='/health'){return new Promise(resolve=>{let u;try{u=new URL(endpoint(base,suffix))}catch{return resolve({ok:false,error:'Некорректный URL'})}const cl=u.protocol==='https:'?https:http;const req=cl.get(u,{timeout:3500,headers:{'User-Agent':'Bookstore-Desktop-Monitor'}},r=>{let b='';r.on('data',x=>b+=x);r.on('end',()=>resolve({ok:r.statusCode>=200&&r.statusCode<300,status:r.statusCode,body:b.slice(0,500),url:u.toString()}));});req.on('timeout',()=>{req.destroy();resolve({ok:false,error:'Тайм-аут',url:u.toString()})});req.on('error',e=>resolve({ok:false,error:e.message,url:u.toString()}));});}
function emitBackend(status, detail=''){ mainWindow?.webContents.send('backend-status',{status,detail,restartCount:backendRestartCount}); }
function packagedServiceWrapper(){ return isDev ? path.join(__dirname,'../service/BookstoreBackend.exe') : path.join(process.resourcesPath,'service','BookstoreBackend.exe'); }
function packagedServiceScript(){ return isDev ? path.join(__dirname,'../../scripts/install_backend_service_packaged.ps1') : path.join(process.resourcesPath,'service-scripts','install_backend_service_packaged.ps1'); }
function packagedUninstallScript(){ return isDev ? path.join(__dirname,'../../scripts/uninstall_backend_service_packaged.ps1') : path.join(process.resourcesPath,'service-scripts','uninstall_backend_service_packaged.ps1'); }
async function runElevatedPowerShell(script,args=[]){
  if(process.platform!=='win32')return {ok:false,error:'Windows-служба доступна только в Windows'};
  const tempScript=path.join(app.getPath('temp'),`bookstore-elevated-${Date.now()}.ps1`);
  const psQuote=value=>`'${String(value).replace(/'/g,"''")}'`;
  const invocation=`$ErrorActionPreference='Stop'\n& ${psQuote(script)} ${args.map(psQuote).join(' ')}\nexit $LASTEXITCODE`;
  try{
    fs.writeFileSync(tempScript,invocation,'utf8');
    const outer=`$p=Start-Process -FilePath 'powershell.exe' -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File "${tempScript.replace(/"/g,'`"')}"' -Verb RunAs -Wait -PassThru; exit $p.ExitCode`;
    const r=spawnSync('powershell.exe',['-NoProfile','-Command',outer],{encoding:'utf8',windowsHide:true,timeout:120000});
    if(r.error)return {ok:false,error:r.error.message};
    if(r.status!==0)return {ok:false,error:r.stderr||r.stdout||`PowerShell завершился с кодом ${r.status}`};
    return {ok:true,output:r.stdout||''};
  }catch(e){return {ok:false,error:e.message};}
  finally{try{fs.unlinkSync(tempScript)}catch{}}
}
async function installWindowsService(){
  if(process.platform!=='win32')return {ok:false,error:'Служба Windows доступна только на Windows'};
  const cfg=config(),runtime=bundledBackend(),wrapper=packagedServiceWrapper(),script=packagedServiceScript();
  if(!fs.existsSync(runtime))return {ok:false,error:'Backend executable не найден в установке. Соберите пакет с Backend Runtime.'};
  if(!fs.existsSync(wrapper))return {ok:false,error:'WinSW не включён. Пересоберите установщик с WinSW.'};
  if(!fs.existsSync(script))return {ok:false,error:'Скрипт установки службы отсутствует в ресурсах приложения.'};
  const dbPath=cfg.dbPath||path.join(process.env.ProgramData||'C:\\ProgramData','BookstoreLibrarySystem','bookstore.db');
  fs.mkdirSync(path.dirname(dbPath),{recursive:true});
  if(backendProcess)await stopBackend();
  if(fs.existsSync(dbPath))try{createBackup('before-service-install')}catch(e){log('WARN','Backup before service installation failed',e.message)}
  const result=await runElevatedPowerShell(script,[runtime,wrapper,dbPath,cfg.secretKey||crypto.randomBytes(48).toString('hex')]);
  if(!result.ok)return result;
  saveConfig({...cfg,dbPath,useWindowsService:true,mode:'local',setupComplete:true});
  const h=await health();
  if(!h.ok)return {ok:false,error:'Служба установлена, но API не отвечает. Проверьте журнал Windows-службы.',installed:true};
  log('INFO','Windows service installed and API health verified');return {ok:true,installed:true,status:serviceQuery().status};
}
async function uninstallWindowsService(){
  if(process.platform!=='win32')return {ok:false,error:'Служба Windows доступна только на Windows'};
  const script=packagedUninstallScript();if(!fs.existsSync(script))return {ok:false,error:'Скрипт удаления службы отсутствует'};
  const result=await runElevatedPowerShell(script,[]);if(result.ok){saveConfig({...config(),useWindowsService:false});log('INFO','Windows service uninstalled');}return result;
}
function serviceQuery(){if(process.platform!=='win32')return {supported:false,installed:false,status:'unsupported'};try{const r=spawnSync('sc.exe',['query','BookstoreBackend'],{encoding:'utf8',windowsHide:true});const text=(r.stdout||'')+' '+(r.stderr||'');if(r.status!==0||/1060|does not exist|FAILED 1060/i.test(text))return {supported:true,installed:false,status:'not-installed'};const m=text.match(/STATE\s*:\s*\d+\s+(\w+)/i);return {supported:true,installed:true,status:(m?.[1]||'unknown').toLowerCase(),raw:text.trim()};}catch(e){return {supported:true,installed:false,status:'error',error:e.message};}}
async function serviceControl(action){const info=serviceQuery();if(!info.installed)return {ok:false,error:'Windows-служба BookstoreBackend не установлена'};try{const r=spawnSync('sc.exe',[action,'BookstoreBackend'],{encoding:'utf8',windowsHide:true});if(r.status!==0)return {ok:false,error:r.stderr||r.stdout||`sc.exe ${action} завершился с кодом ${r.status}`};const target=action==='start'?'running':action==='stop'?'stopped':null;if(target){for(let i=0;i<20;i++){const current=serviceQuery();if(current.status===target)return {ok:true,status:current.status};await new Promise(resolve=>setTimeout(resolve,500));}return {ok:false,error:`Служба не перешла в состояние ${target} за 10 секунд`,status:serviceQuery().status};}return {ok:true,status:serviceQuery().status};}catch(e){return {ok:false,error:e.message};}}
function scheduleBackendRestart(code){if(quitting||intentionalBackendStop||config().mode!=='local'||config().autoRestartBackend===false)return;const now=Date.now();if(now-backendStartedAt>BACKEND_RESTART_WINDOW_MS)backendRestartCount=0;if(backendRestartCount>=BACKEND_RESTART_LIMIT){log('ERROR','Backend restart limit reached');emitBackend('failed','Сервер неоднократно завершался. Автоматические перезапуски остановлены; откройте журнал.');return;}backendRestartCount++;const delay=Math.min(30000,1000*Math.pow(2,backendRestartCount-1));log('WARN',`Backend auto-restart #${backendRestartCount} in ${delay}ms (exit ${code})`);emitBackend('restarting',`Аварийное завершение. Перезапуск ${backendRestartCount}/${BACKEND_RESTART_LIMIT} через ${Math.round(delay/1000)} сек.`);clearTimeout(backendRestartTimer);backendRestartTimer=setTimeout(()=>{if(!quitting&&!backendProcess)startBackend({automatic:true}).then(r=>{if(!r.ok)log('ERROR','Auto-restart failed',r.error);});},delay);}
function run(command,args,options={}){ return new Promise((resolve,reject)=>{ const p=spawn(command,args,{...options,windowsHide:true});let out='',err='';p.stdout?.on('data',d=>out+=d);p.stderr?.on('data',d=>err+=d);p.on('error',reject);p.on('close',code=>code===0?resolve(out):reject(new Error(err||out||`process exit ${code}`)));}); }
async function setupPythonEnvironment(){
  if(!isDev && fs.existsSync(bundledBackend())) return null;
  const cfg=config(), selected=cfg.pythonPath||'python';
  try{await run(selected,['--version']);}catch(e){throw new Error('Python не найден. Установите Python 3.11+ и укажите путь в настройках. '+e.message);}
  const envDir=pyEnvDir(), exe=pythonExe();
  if(!fs.existsSync(exe)){ emitBackend('installing','Создание виртуального окружения…'); await run(selected,['-m','venv',envDir]); }
  emitBackend('installing','Установка зависимостей Backend…');
  const marker=path.join(envDir,'requirements-installed.marker');
  if(!fs.existsSync(marker)){ await run(exe,['-m','pip','install','--upgrade','pip']); await run(exe,['-m','pip','install','-r',path.join(backendDir(),'requirements.txt')]); fs.writeFileSync(marker,new Date().toISOString()); }
  return exe;
}
async function startBackend(options={}){
  if(process.env.BOOKSTORE_EXTERNAL_BACKEND==='1'){const h=await requestHealth('http://127.0.0.1:8000/api/v1');if(h.ok){emitBackend('running','Backend запущен внешним START_ALL.bat');return {ok:true,external:true};}emitBackend('error','Внешний Backend недоступен');return {ok:false,error:'Backend запускается отдельно через START_ALL.bat'};}
  if(backendProcess) return {ok:true,already:true};
  if(backendRestartTimer&&!options.automatic){clearTimeout(backendRestartTimer);backendRestartTimer=null;}
  if(process.platform==='win32'&&config().useWindowsService){const svc=serviceQuery();if(svc.installed){if(svc.status!=='running'){const sr=await serviceControl('start');if(!sr.ok)return sr;}emitBackend('starting','Ожидание Windows-службы…');for(let i=0;i<20;i++){await new Promise(r=>setTimeout(r,700));const h=await requestHealth('http://127.0.0.1:8000/api/v1');if(h.ok){emitBackend('running','Backend работает как Windows-служба');return {ok:true,service:true};}}return {ok:false,error:'Windows-служба запущена, но API не ответил за 14 секунд'};}}
  const cfg=config(); if(cfg.autoBackup && fs.existsSync(cfg.dbPath)){try{createBackup('prestart');}catch(e){emitBackend('warning','Не удалось создать резервную копию: '+e.message);}} if(cfg.mode!=='local') return {ok:false,error:'Выбран удалённый сервер'};
  try{ const py=await setupPythonEnvironment(); fs.mkdirSync(path.dirname(cfg.dbPath),{recursive:true});
    const env={...process.env, DATABASE_URL:`sqlite:///${cfg.dbPath.replace(/\\/g,'/')}`, APP_ENV:'desktop', APP_DEBUG:'false', DEMO_MODE:'false', SECRET_KEY:cfg.secretKey||crypto.randomBytes(48).toString('hex')}; if(!cfg.secretKey){saveConfig({...cfg,secretKey:env.SECRET_KEY});}
    if(!isDev && fs.existsSync(bundledBackend())) backendProcess=spawn(bundledBackend(),['--host','127.0.0.1','--port','8000','--database',cfg.dbPath],{cwd:app.getPath('userData'),env,windowsHide:true});
    else backendProcess=spawn(py,['-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000'],{cwd:backendDir(),env,windowsHide:true});
    intentionalBackendStop=false; backendStartedAt=Date.now();
    backendProcess.stdout.on('data',d=>{const m=String(d).trim();log('BACKEND',m);emitBackend('running',m.slice(-500));}); backendProcess.stderr.on('data',d=>{const m=String(d).trim();log('BACKEND',m);emitBackend('running',m.slice(-500));});
    backendProcess.on('close',code=>{backendProcess=null;log('WARN',`Backend завершился (${code})`);if(intentionalBackendStop||quitting){emitBackend('stopped','Backend остановлен');intentionalBackendStop=false;}else{emitBackend('stopped',`Backend завершился (${code})`);scheduleBackendRestart(code);}}); backendProcess.on('error',e=>{backendProcess=null;log('ERROR','Ошибка запуска Backend',e.message);emitBackend('error',e.message)});
    emitBackend('starting','Запуск API…'); log('INFO','Запуск Backend');
    for(let i=0;i<25;i++){await new Promise(r=>setTimeout(r,700));const h=await requestHealth('http://127.0.0.1:8000/api/v1');if(h.ok){emitBackend('running','Локальный API доступен');log('INFO','Backend готов');return {ok:true};} if(!backendProcess)break;}
    return {ok:false,error:'Сервер не ответил за ожидаемое время. Проверьте журнал.'};
  }catch(e){log('ERROR','Backend startup failed',e.stack||e.message);emitBackend('error',e.message);return {ok:false,error:e.message};}
}
async function stopBackend(){if(process.env.BOOKSTORE_EXTERNAL_BACKEND==='1'){emitBackend('stopped','Внешний Backend не управляется Desktop');return {ok:true,external:true};}if(process.platform==='win32'&&config().useWindowsService&&serviceQuery().installed){emitBackend('stopping','Остановка Windows-службы…');const r=await serviceControl('stop');emitBackend(r.ok?'stopped':'error',r.ok?'Windows-служба остановлена':r.error);return r;}if(!backendProcess)return {ok:true,already:true};intentionalBackendStop=true;clearTimeout(backendRestartTimer);backendRestartTimer=null;emitBackend('stopping','Остановка API…');const p=backendProcess;backendProcess=null;return new Promise(resolve=>{let settled=false;const finish=()=>{if(settled)return;settled=true;resolve({ok:true});};p.once('close',finish);try{p.kill();}catch{finish();}setTimeout(finish,4500);});}
function health(){const cfg=config();const base=cfg.mode==='local'?'http://127.0.0.1:8000/api/v1':cfg.remoteApiBase;return requestHealth(base);}
function createSplash(){splashWindow=new BrowserWindow({width:460,height:300,frame:false,transparent:false,alwaysOnTop:true,center:true,backgroundColor:'#101d2b',resizable:false,webPreferences:{contextIsolation:true,nodeIntegration:false,sandbox:true}});splashWindow.loadFile(path.join(__dirname,'splash.html'));}
function createWindow(){mainWindow=new BrowserWindow({width:1420,height:900,minWidth:1000,minHeight:650,show:false,backgroundColor:'#101d2b',title:'Bookstore — Управление',icon:icon(),webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true}});mainWindow.once('ready-to-show',()=>{mainWindow.show();if(splashWindow&&!splashWindow.isDestroyed())splashWindow.close();log('INFO','Main window ready');});
  if(isDev) { if(!config().setupComplete) mainWindow.loadFile(path.join(__dirname,'setup.html')); else mainWindow.loadURL('http://127.0.0.1:5174'); } else { if(!config().setupComplete) mainWindow.loadFile(path.join(__dirname,'setup.html')); else mainWindow.loadFile(path.join(process.resourcesPath,'admin','dist','index.html')); }
  let apiPrefilled=false; mainWindow.webContents.on('dom-ready', async()=>{ if(config().setupComplete&&!apiPrefilled){ const c=config(); const api=c.mode==='local'?'http://127.0.0.1:8000/api/v1':c.remoteApiBase; try{const current=await mainWindow.webContents.executeJavaScript(`localStorage.getItem('bookstore_api')`); if(current!==api){await mainWindow.webContents.executeJavaScript(`localStorage.setItem('bookstore_api', ${JSON.stringify(api)});`);apiPrefilled=true;mainWindow.webContents.reload();}else apiPrefilled=true;}catch{apiPrefilled=true;} } });
  mainWindow.webContents.setWindowOpenHandler(({url})=>{shell.openExternal(url);return {action:'deny'}});
  mainWindow.on('close',e=>{if(!quitting&&config().minimizeToTray&&tray){e.preventDefault();mainWindow.hide();}});
}
function createTray(){tray=new Tray(icon());tray.setToolTip('Bookstore Library System');tray.setContextMenu(Menu.buildFromTemplate([{label:'Открыть Bookstore',click:()=>{mainWindow?.show();mainWindow?.focus()}},{label:'Мониторинг системы',click:()=>openMonitor()},{label:'Журнал приложения',click:()=>openLogs()},{label:'Настройки Desktop',click:()=>openSettings()},{label:'Проверить обновления',click:async()=>{const r=await checkUpdate();dialog.showMessageBox({type:r.available?'info':'warning',message:r.message||r.error||'Проверка завершена',detail:r.notes||''}).then(({response})=>{if(r.available&&response===0)shell.openExternal(r.downloadUrl)});}},{label:'Статус API',click:async()=>{const h=await health();dialog.showMessageBox({type:h.ok?'info':'warning',title:'API',message:h.ok?'Сервер доступен':'Сервер недоступен',detail:h.error||`HTTP ${h.status}`})}},{label:'Запустить локальный сервер',click:()=>startBackend()},{label:'Остановить локальный сервер',click:()=>stopBackend()},{type:'separator'},{label:'Выход',click:()=>{quitting=true;stopBackend();app.quit()}}]));tray.on('double-click',()=>{mainWindow?.show();mainWindow?.focus()});}
function menus(){
  const template=[
    {label:'Файл',submenu:[
      {label:'Открыть',accelerator:'Ctrl+Shift+O',click:()=>mainWindow?.show()},
      {label:'Настройка подключения',click:()=>openSettings()},
      {label:'Мониторинг системы',click:()=>openMonitor()},
      {label:'Журнал приложения',click:()=>openLogs()},
      {label:'Проверить API',click:async()=>{const h=await health();dialog.showMessageBox({type:h.ok?'info':'warning',message:h.ok?'API доступен':'API недоступен',detail:h.error||`HTTP ${h.status}`});}},
      {type:'separator'},{label:'Выход',accelerator:'Alt+F4',click:()=>{quitting=true;app.quit();}}
    ]},
    {label:'Сервер',submenu:[
      {label:'Запустить локальный',click:()=>startBackend()},
      {label:'Остановить локальный',click:()=>stopBackend()},
      {label:'Мониторинг',click:()=>openMonitor()},
      {label:'Проверить обновления',click:async()=>{const r=await checkUpdate();dialog.showMessageBox({type:r.available?'info':'warning',message:r.message||r.error||'Проверка завершена',detail:r.notes||''}).then(({response})=>{if(r.available&&response===0)shell.openExternal(r.downloadUrl)});}},
      {label:'Проверить статус',click:async()=>{const h=await health();dialog.showMessageBox({type:h.ok?'info':'warning',message:h.ok?'Сервер доступен':'Сервер недоступен',detail:h.error||`HTTP ${h.status}`});}}
    ]},
    {label:'Вид',submenu:[{role:'reload'},{role:'toggleDevTools'},{type:'separator'},{role:'zoomIn'},{role:'zoomOut'},{role:'resetZoom'},{role:'togglefullscreen'}]},
    {label:'Справка',submenu:[{label:'О программе',click:()=>dialog.showMessageBox({title:'Bookstore Library System',message:'Настольная система управления книжным магазином',detail:`Версия ${app.getVersion()} · Electron`})}]}
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}
let settingsWindow, monitorWindow, logsWindow;
function openLogs(){if(logsWindow&&!logsWindow.isDestroyed()){logsWindow.focus();return;}logsWindow=new BrowserWindow({width:900,height:700,parent:mainWindow,title:'Журнал приложения',backgroundColor:'#101d2b',webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true}});logsWindow.loadFile(path.join(__dirname,'logs.html'));logsWindow.on('closed',()=>logsWindow=null);}
function openSettings(){ if(settingsWindow&&!settingsWindow.isDestroyed()){settingsWindow.focus();return;} settingsWindow=new BrowserWindow({width:760,height:760,parent:mainWindow,modal:false,title:'Настройки Desktop',backgroundColor:'#101d2b',webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true}});settingsWindow.loadFile(path.join(__dirname,'settings.html'));settingsWindow.on('closed',()=>settingsWindow=null);}
function openMonitor(){ if(monitorWindow&&!monitorWindow.isDestroyed()){monitorWindow.focus();return;} monitorWindow=new BrowserWindow({width:760,height:720,parent:mainWindow,modal:false,title:'Мониторинг Bookstore',backgroundColor:'#101d2b',webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true}});monitorWindow.loadFile(path.join(__dirname,'monitor.html'));monitorWindow.on('closed',()=>monitorWindow=null);}
async function validateSqlite(file){if(!fs.existsSync(file))return {ok:false,error:'Файл не найден'};try{const py=config().pythonPath||'python';const script='import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute(\"PRAGMA integrity_check\").fetchone()[0]); c.close()';const result=await run(py,['-c',script,file]);if(result.trim()!=='ok')return {ok:false,error:'SQLite integrity_check не прошёл: '+result};return {ok:true};}catch(e){const fd=fs.openSync(file,'r');const b=Buffer.alloc(16);fs.readSync(fd,b,0,16,0);fs.closeSync(fd);return b.toString('utf8')==='SQLite format 3\0'?{ok:true,warning:'Проверена сигнатура SQLite; полная проверка недоступна'}:{ok:false,error:'Файл не является SQLite'};}}
function redactDiagnostics(text){return String(text||'').replace(/(secret[_-]?key|access[_-]?token|refresh[_-]?token|authorization|password|passwd)(\s*[:=]\s*)([^\s,;]+)/gi,'$1$2[REDACTED]').replace(/Bearer\s+[A-Za-z0-9._~+\/-]+=*/gi,'Bearer [REDACTED]');}
async function checkUpdate(){const url=config().updateManifestUrl;if(!url)return {ok:false,message:'URL manifest обновлений не задан в настройках.'};try{const m=await fetchJson(url);if(!m.version||!m.downloadUrl)return {ok:false,message:'Manifest должен содержать version и downloadUrl'};const cur=app.getVersion().split('.').map(Number),latest=String(m.version).split('.').map(Number);let newer=false;for(let i=0;i<Math.max(cur.length,latest.length);i++){if((latest[i]||0)>(cur[i]||0)){newer=true;break;}if((latest[i]||0)<(cur[i]||0))break;}return {ok:true,available:newer,current:app.getVersion(),latest:m.version,downloadUrl:m.downloadUrl,notes:m.notes||'',message:newer?`Доступна версия ${m.version}.`:`Установлена актуальная версия ${app.getVersion()}.`};}catch(e){return {ok:false,error:e.message}}}
function registerIpc(){ipcMain.handle('desktop:get-config',()=>config());ipcMain.handle('desktop:logs',()=>logTail(500));ipcMain.handle('desktop:export-diagnostics',async()=>{const report={generatedAt:new Date().toISOString(),version:app.getVersion(),platform:os.platform(),arch:os.arch(),electron:process.versions.electron,mode:config().mode,dbPath:config().dbPath,api:config().mode==='local'?'http://127.0.0.1:8000/api/v1':config().remoteApiBase,log:redactDiagnostics(logTail(500))};const r=await dialog.showSaveDialog(mainWindow,{title:'Сохранить диагностический отчёт',defaultPath:`bookstore-diagnostics-${new Date().toISOString().slice(0,10)}.json`,filters:[{name:'JSON report',extensions:['json']}]});if(r.canceled)return {ok:false,canceled:true};try{fs.writeFileSync(r.filePath,JSON.stringify(report,null,2),'utf8');return {ok:true,path:r.filePath}}catch(e){return {ok:false,error:e.message}}});ipcMain.handle('desktop:diagnostics',()=>({version:app.getVersion(),platform:os.platform(),arch:os.arch(),electron:process.versions.electron,mode:config().mode,dbPath:config().dbPath,api:config().mode==='local'?'http://127.0.0.1:8000/api/v1':config().remoteApiBase,log:logTail(250)}));ipcMain.handle('desktop:save-config',(_,c)=>{saveConfig({...config(),...c});app.setLoginItemSettings({openAtLogin:!!c.launchAtLogin,path:process.execPath});return config()});ipcMain.handle('desktop:health',()=>health());ipcMain.handle('desktop:start-backend',()=>startBackend());ipcMain.handle('desktop:stop-backend',()=>stopBackend());ipcMain.handle('desktop:service-status',()=>serviceQuery());ipcMain.handle('desktop:service-control',(_,action)=>serviceControl(action));ipcMain.handle('desktop:install-service',()=>installWindowsService());ipcMain.handle('desktop:uninstall-service',()=>uninstallWindowsService());ipcMain.handle('desktop:python-check',async(_,p)=>{try{const out=await run(p||'python',['--version']);return {ok:true,version:out.trim()}}catch(e){return {ok:false,error:e.message}}});ipcMain.handle('desktop:choose-db',async()=>{const r=await dialog.showSaveDialog(mainWindow,{title:'Путь к локальной базе данных',defaultPath:config().dbPath,filters:[{name:'SQLite database',extensions:['db','sqlite','sqlite3']}]});return r.canceled?null:r.filePath});ipcMain.handle('desktop:backup',async()=>{const source=config().dbPath;if(!fs.existsSync(source))return {ok:false,error:'База ещё не создана'};const r=await dialog.showSaveDialog(mainWindow,{defaultPath:`bookstore_backup_${new Date().toISOString().replace(/[:.]/g,'-')}.db`,filters:[{name:'SQLite backup',extensions:['db']}]});if(r.canceled)return {ok:false,canceled:true};const wasRunning=!!backendProcess,serviceWasRunning=process.platform==='win32'&&config().useWindowsService&&serviceQuery().status==='running';try{if(wasRunning||serviceWasRunning){const stopped=await stopBackend();if(!stopped.ok)return {ok:false,error:'Не удалось остановить Backend перед резервным копированием: '+stopped.error};}fs.copyFileSync(source,r.filePath);const validation=await validateSqlite(r.filePath);if(!validation.ok){try{fs.unlinkSync(r.filePath)}catch{};return {ok:false,error:'Созданная копия не прошла проверку: '+validation.error};}return {ok:true,path:r.filePath,warning:validation.warning||null};}catch(e){return {ok:false,error:e.message}}finally{if(wasRunning||serviceWasRunning){const restarted=await startBackend();if(!restarted.ok)log('ERROR','Backend restart after backup failed',restarted.error);}}});ipcMain.handle('desktop:monitor',async()=>{const m=monitorData();const cfg=config();const base=cfg.mode==='local'?'http://127.0.0.1:8000/api/v1':cfg.remoteApiBase;m.api=await requestHealth(base,'/health');m.readiness=await requestHealth(base,'/health/ready');if(!m.api.ok)log('ERROR','API health check failed',`${m.api.url||base} · ${m.api.error||'HTTP '+m.api.status}`);else log('INFO','API health check OK',m.api.url);if(!m.readiness.ok)log('WARN','API readiness check failed',`${m.readiness.url||base} · ${m.readiness.error||'HTTP '+m.readiness.status}`);return m;});ipcMain.handle('desktop:backup-now',async()=>{const c=config();if(!fs.existsSync(c.dbPath))return {ok:false,error:'База не найдена'};const wasRunning=!!backendProcess,serviceWasRunning=process.platform==='win32'&&c.useWindowsService&&serviceQuery().status==='running';try{if(wasRunning||serviceWasRunning){const stopped=await stopBackend();if(!stopped.ok)return {ok:false,error:'Не удалось остановить Backend: '+stopped.error};}const p=createBackup('manual');if(!p)return {ok:false,error:'Не удалось создать резервную копию'};const validation=await validateSqlite(p);if(!validation.ok){try{fs.unlinkSync(p)}catch{};return {ok:false,error:'Резервная копия не прошла проверку: '+validation.error};}return {ok:true,path:p,warning:validation.warning||null};}catch(e){return {ok:false,error:e.message}}finally{if(wasRunning||serviceWasRunning){const restarted=await startBackend();if(!restarted.ok)log('ERROR','Backend restart after backup-now failed',restarted.error);}}});ipcMain.handle('desktop:restore-backup',async()=>{
    const picker=await dialog.showOpenDialog(mainWindow,{title:'Выберите резервную копию',properties:['openFile'],filters:[{name:'SQLite backup',extensions:['db','sqlite','bak']}]});
    if(picker.canceled||!picker.filePaths[0])return {ok:false,canceled:true};
    const source=picker.filePaths[0],validation=await validateSqlite(source);
    if(!validation.ok)return validation;
    const c=config(),wasRunning=!!backendProcess,serviceWasRunning=process.platform==='win32'&&c.useWindowsService&&serviceQuery().status==='running';
    try{
      if(wasRunning||serviceWasRunning){
        const stopped=await stopBackend();
        if(!stopped.ok)return {ok:false,error:'Не удалось остановить Backend перед восстановлением: '+stopped.error};
      }
      if(fs.existsSync(c.dbPath)){
        try{
          const preRestore=createBackup('before-restore');
          if(!preRestore||!fs.existsSync(preRestore))return {ok:false,error:'Не удалось создать резервную копию текущей базы. Восстановление отменено.'};
        }catch(e){
          log('ERROR','Backup before restore failed',e.message);
          return {ok:false,error:'Не удалось создать резервную копию текущей базы. Восстановление отменено: '+e.message};
        }
      }
      fs.mkdirSync(path.dirname(c.dbPath),{recursive:true});
      const tempRestore=c.dbPath+'.restore.tmp',rollbackFile=c.dbPath+'.restore-old';
      try{fs.unlinkSync(tempRestore)}catch{}
      try{fs.unlinkSync(rollbackFile)}catch{}
      fs.copyFileSync(source,tempRestore);
      const restored=await validateSqlite(tempRestore);
      if(!restored.ok){try{fs.unlinkSync(tempRestore)}catch{};return {ok:false,error:'Копия для восстановления не прошла проверку: '+restored.error};}
      for(const suffix of ['-wal','-shm']){try{fs.unlinkSync(c.dbPath+suffix)}catch{}}
      if(fs.existsSync(c.dbPath))fs.renameSync(c.dbPath,rollbackFile);
      try{
        fs.renameSync(tempRestore,c.dbPath);
        try{fs.unlinkSync(rollbackFile)}catch{}
        return {ok:true,warning:validation.warning||null};
      }catch(commitError){
        if(!fs.existsSync(c.dbPath)&&fs.existsSync(rollbackFile)){
          try{fs.renameSync(rollbackFile,c.dbPath)}catch(rollbackError){
            log('FATAL','Database restore rollback failed',rollbackError.message);
            return {ok:false,error:'Ошибка восстановления БД и возврата исходной базы: '+rollbackError.message};
          }
        }
        throw commitError;
      }
    }catch(e){return {ok:false,error:e.message}}
    finally{
      if(wasRunning||serviceWasRunning){
        const restarted=await startBackend();
        if(!restarted.ok)log('ERROR','Backend restart after restore failed',restarted.error);
      }
    }
  });ipcMain.handle('desktop:check-update',()=>checkUpdate());ipcMain.handle('desktop:open-external',(_,url)=>{try{const u=new URL(url);if(['https:','http:'].includes(u.protocol))return shell.openExternal(url);return false;}catch{return false}});ipcMain.handle('desktop:open-settings',()=>openSettings());ipcMain.handle('desktop:open-monitor',()=>openMonitor());ipcMain.handle('desktop:open-logs',()=>openLogs());ipcMain.handle('desktop:open-path',(_,p)=>p?shell.openPath(p):Promise.resolve(''));
  ipcMain.handle('desktop:reset-setup',()=>{saveConfig({...config(),setupComplete:false});mainWindow?.loadFile(path.join(__dirname,'setup.html'));return true;});
  ipcMain.handle('desktop:open-admin',()=>{if(isDev)mainWindow?.loadURL('http://127.0.0.1:5174');else mainWindow?.loadFile(path.join(process.resourcesPath,'admin','dist','index.html'));return true;});}
app.whenReady().then(async()=>{if(!app.requestSingleInstanceLock()){app.quit();return;}app.on('second-instance',()=>{mainWindow?.show();mainWindow?.focus();});app.setAppUserModelId('local.bookstore.librarysystem');log('INFO',`Application start ${app.getVersion()}`);app.on('render-process-gone',(_,webContents,details)=>log('ERROR','Renderer crashed',JSON.stringify(details)));app.on('child-process-gone',(_,details)=>log('ERROR','Child process crashed',JSON.stringify(details)));registerIpc();const cfg=config();app.setLoginItemSettings({openAtLogin:!!cfg.launchAtLogin,path:process.execPath});createSplash();createWindow();createTray();menus();if(cfg.setupComplete&&cfg.mode==='local'&&process.env.BOOKSTORE_EXTERNAL_BACKEND!=='1')startBackend();app.on('activate',()=>{if(BrowserWindow.getAllWindows().length===0)createWindow();else mainWindow?.show()});});
app.on('before-quit',()=>{quitting=true;log('INFO','Application exit');try{backendProcess?.kill()}catch{}});app.on('uncaughtException',e=>{log('FATAL','Uncaught exception',e.stack||e.message);dialog.showErrorBox('Bookstore Desktop — ошибка',e.message);});app.on('unhandledRejection',e=>log('ERROR','Unhandled rejection',e?.stack||String(e)));app.on('child-process-gone',(_,details)=>log('ERROR','Child process gone',JSON.stringify(details)));app.on('will-quit',()=>log('INFO','Will quit')); app.on('window-all-closed',()=>{if(process.platform!=='darwin'&&!tray)app.quit()});
