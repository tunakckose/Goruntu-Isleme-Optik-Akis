import React,{useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {Activity,History,BookOpen,Video,Upload,CloudUpload,Camera,SlidersHorizontal,
  ArrowRight,ArrowLeft,ChevronDown,ChevronRight,Check,FolderOpen,X,Download,
  Timer,Gauge,Route,TriangleAlert,LoaderCircle,Play,Square,RefreshCw,Film,Expand,FileText} from 'lucide-react'

const tests={
  sprint:['Sprint','Doğrusal hız','Üç koniyi eşit aralıkla diz. Sporcunun çıkıştan önce ve bitiş çizgisinden sonra görüntüde kaldığından emin ol.'],
  '505':['505','Çeviklik','Kırmızı geçiş konisini ve sarı dönüş konisini kadraja al. Sporcu kapıdan geçmeden önce kayda başla.'],
  mekik:['Mekik','Yön değişimi','Üç eşit aralıklı koniyi göster. 5-10-5 için ortadan, dört bölümlü uyarlama için uçtan başla.'],
  spider:['Tenis Spider','Koni taşıma','Beş sarı veya parlak kırmızı koniyi tek tek merkeze taşı. Başta ve sonda beş koni de ayrı ayrı görünsün.']
}
const order=['sprint','505','mekik','spider']
const num=n=>Number(n).toLocaleString('tr-TR',{minimumFractionDigits:2, maximumFractionDigits:2})
const time=n=>String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0')
const storage='tempo.gecmis.v1'
function Result({data,back}){
  const {sonuc:r,dosyalar:files}=data
  const splits=r.turlar?.map(t=>[t.tur+'. tur',t.tur_s])||r.bolumler?.map(t=>[t.bolum+'. bölüm',t.sure_s])||
    (r.test==='505'?[['Gidiş',r.gidis_s],['Dönüş',r.donus_s]]:[['İlk yarı',r.ilk_yari_s],['İkinci yarı',r.ikinci_yari_s]])
  const max=Math.max(...splits.map(s=>s[1]))
  const m=r.mesafe_m||r.nominal_mesafe_m
  return <>
    <button className="link" onClick={back}><ArrowLeft/>Geri dön</button>
    <div className="title"><h1>{tests[r.test][0]} sonucu</h1></div>
    <p className="sub">{r.video} · {r.zaman_kaynagi}</p>
    <div className="stats">{[[Timer,'Toplam süre',num(r.sure_s??r.toplam_s),'sn'],[Gauge,'Ortalama hız',r.ortalama_m_s?num(r.ortalama_m_s*3.6):'—','km/sa'],[Route,'Mesafe',m??'—','m']].map(([Icon,label,v,u])=>
      <div key={label} className="panel"><h2><Icon/>{label}</h2><strong>{v} <small>{v!=='—'?u:''}</small></strong></div>)}</div>
    <div className="columns">
      <section className="panel"><h2><Activity/>Bölüm süreleri</h2>
        {splits.map(([name,v])=><div className="bar" key={name}><div className="row"><b>{name}</b>{num(v)} sn</div><div><i style={{width:v/max*100+'%'}}/></div></div>)}
      </section>
      <section className="panel"><h2><Download/>Raporlar</h2>
        {Object.entries(files).map(([name,url])=><a className="report" key={name} href={url} download={name}><FileText/>{name}<Download/></a>)}
      </section>
    </div>
    <section className="panel gallery"><div className="row"><h2><Film/>Kontrol kareleri</h2><a href={files['gecisler.jpg']} target="_blank" rel="noreferrer"><Expand/>Büyüt</a></div>
      <p>Sonuçlar video üzerinden tahmin edildi. Geçiş anlarını görüntülerle karşılaştır.</p>
      <img src={files['gecisler.jpg']} alt="Analizde seçilen kareler"/></section>
  </>
}

function App(){
  const [test,pick]=useState('sprint'),[opts,update]=useState(defaults('sprint'))
  const [file,setFile]=useState(null),[stamp,setStamp]=useState(null),[mode,setMode]=useState('file')
  const [page,setPage]=useState('new'), [result,setResult]=useState(null)
  const [busy,setBusy]=useState(false),[error,showError]=useState(''),[online,setOnline]=useState(null)
  const [past,setPast]=useState(remembered)
  const dialog=useRef()
  useEffect(()=>{
    const ping=()=>fetch('/api/testler').then(r=>setOnline(r.ok)).catch(()=>setOnline(false))
    ping();const timer=setInterval(ping,30000);return ()=>clearInterval(timer)
  },[])
  function navigate(p){
    setMode('file');showError('');setResult(null);setPage(p);window.scrollTo(0,0)
  }
  async function request(url,options){
    setBusy(true);showError('')
    try{
      const response=await fetch(url,options)
      const r=await response.json()
      if(!response.ok)throw Error(typeof r.detail==='string'?r.detail:'Alanları ve ölçüm ayarlarını kontrol et.')
      if(options){
        const h=[{id:r.id,test,name:file.name,date:Date.now(),seconds:r.sonuc.sure_s??r.sonuc.toplam_s},...past].slice(0,40)
        setPast(h)
        try{localStorage.setItem(storage,JSON.stringify(h))}catch{}
      }
      setResult(r);window.scrollTo(0,0)
    }catch(e){showError(e instanceof TypeError?'Sunucuya ulaşılamadı. Yerel sunucuyu kontrol et.':e.message)}
    finally{setBusy(false)}
  }
  function submit(e){
    e.preventDefault()
    if(!file){showError(mode==='cam'?'Önce kaydı tamamla.':'Önce bir video seç veya kamera kaydı al.');return}
    const data=new FormData()
    data.append('video',file)
    if(stamp)data.append('zaman',stamp)
    for(const [key,value] of Object.entries(opts)) if(value!=='')data.append(key,value)
    request('/api/analiz/'+test,{method:'POST',body:data})
  }
  return <>
    <header><div className="wrap head">
      <button className="brand" aria-label="Tempo" disabled={busy} onClick={()=>navigate('new')}>
        <svg viewBox="240 76 888 760" aria-hidden="true"><use href="#tempo-logo"/></svg>
        <svg viewBox="185 852 972 284" aria-hidden="true"><use href="#tempo-logo"/></svg>
      </button>
      <nav>{[['new',Activity,'Yeni analiz'],['history',History,'Geçmiş']].map(([key,Icon,label])=>
        <button key={key} disabled={busy} aria-current={page===key?'page':undefined} onClick={()=>navigate(key)}><Icon/>{label}</button>)}</nav>
      <div className={'status '+(online?'ok':'')}><i/>{online===null?'Bağlanıyor':online?'Sistem hazır':'Çevrimdışı'}</div>
    </div></header>
    <main className="wrap">
      {result?<Result data={result} back={()=>navigate(page)}/>:page==='history'?<>
        <h1>Analiz geçmişi</h1><p className="sub">Bu tarayıcıda tamamlanan son 40 ölçüm</p>
        <section className="panel">{!past.length&&<p>İlk analizini tamamladığında sonuçlar burada görünecek.</p>}
          {past.map(item=><button key={item.id} className="history" disabled={busy} onClick={()=>request('/api/analiz/'+item.id)}>
            <span>{tests[item.test][0]}<small>{item.name}</small></span><small>{new Date(item.date).toLocaleString('tr-TR')}</small><b>{num(item.seconds)} sn</b><ChevronRight/></button>)}
        </section></>:<>
        <div className="title"><h1>Yeni analiz</h1><button className="guide" onClick={()=>dialog.current.showModal()}><BookOpen/>Çekim rehberi</button></div>
        <p className="sub">Test türünü seç, videonu yükle veya kamerayla kaydet.</p>
        <form onSubmit={submit}><fieldset disabled={busy}>
          <div className="cards">{order.map((id,i)=><button key={id} type="button" aria-pressed={id===test} onClick={()=>{
            if(id===test)return
            pick(id);update(defaults(id));showError('');setStamp(null)
          }}><div><strong>{tests[id][0]}</strong><span>{tests[id][1]}</span></div><Diagram index={i}/>{test===id&&<i><Check size={12} strokeWidth={3}/></i>}</button>)}</div>
          <div className="columns">
            <Source {...{file,setFile,mode,setMode,error:showError}}/>
            <Settings key={test} {...{test,opts,busy,stamp:setStamp,change:(k,v)=>update(o=>({...o,[k]:v}))}}/>
          </div>
        </fieldset></form>
        {busy&&<div className="notice" role="status"><LoaderCircle className="spin"/>Video işleniyor. Bu sekmeyi açık tut.</div>}
      </>}
      {error&&<div className="notice error" role="alert"><TriangleAlert/>{error}</div>}
      <footer><span>Tempo · Saha analizi</span><a target="_blank" rel="noreferrer" href="/docs">API belgeleri <ChevronRight/></a></footer>
    </main>
    <dialog ref={dialog}><div className="row"><h2><BookOpen/>Çekim rehberi</h2><button aria-label="Kapat" onClick={()=>dialog.current.close()}><X/></button></div>
      <p>Kamerayı sabitle. Bir sporcu ve tüm koniler kadrajda kalsın. Başlangıçta ve bitişte birer saniye bekle. Normal hızda, iyi ışıkta çek.</p>
      {order.map(id=><p key={id}><b>{tests[id][0]}</b> · {tests[id][2]}</p>)}
      <p>Videonun yüklenen kopyası işlemden sonra silinir. Rapor ve kontrol kareleri bu bilgisayarda kalır.</p>
    </dialog>
  </>
}
createRoot(document.getElementById('root')).render(<App/>)
function remembered(){try{return JSON.parse(localStorage.getItem(storage))||[]}catch{return []}}
const defaults=t=>({mesafe:t==='sprint'?'10':t==='505'?'10':'',aci:'otomatik',rota:'otomatik'})
function Diagram({index}){
  const paths=['M9 43L79 10','M12 37L59 12Q73 6 78 16T70 30L28 49',
    'M42 38L77 19L62 11L8 37L24 46L50 33','M43 42L8 30M43 42L20 14M43 42L44 7M43 42L68 14M43 42L80 30']
  const points=[[[9,43],[44,26],[79,10]],[[12,37],[78,16],[28,49]],[[42,38],[77,19],[8,37]],[[43,42],[8,30],[20,14],[44,7],[68,14],[80,30]]]
  return <svg className="diagram" viewBox="0 0 90 56" aria-hidden="true">
    <path d={paths[index]} fill="none" stroke="currentColor" strokeDasharray="4 3" strokeWidth="2"/>
    {points[index].map(([x,y],i)=><circle key={i} cx={x} cy={y} r={i?3.6:5} stroke="currentColor" strokeWidth="2.2" fill={i?'currentColor':'white'}/>)}
  </svg>
}
function Track(){return <svg className="track" viewBox="0 0 720 330" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <defs><pattern id="grid" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".85" fill="#b8f2d6" opacity=".24"/></pattern></defs>
  <rect width="720" height="330" fill="url(#grid)"/>
  {[0,1].map(j=><g key={j} transform={j?'rotate(180 360 165)':''}>
    {Array.from({length:10},(_,i)=><path key={i} d={`M${-175+26*i} 390 L${54+26*i} 72 Q${121+26*i} -20 ${-35+26*i} -100`} fill="none" stroke={i===5?'#b3ed56':'#75bd91'} strokeWidth={i===5?2:1} opacity={i===5?.68:.4}/>)}
    <path d="M14 204L139 294M4 218L129 308" stroke="#b6e6ab" strokeDasharray="3 9" opacity=".6"/>
  </g>)}
</svg>}
function useUrl(file){
  const [url,set]=useState('')
  useEffect(()=>{const u=file?URL.createObjectURL(file):'';set(u);return ()=>{if(u)URL.revokeObjectURL(u)}},[file])
  return url
}
function CameraInput({onFile,error}){
  const ref=useRef(), recorder=useRef()
  const [state,set]=useState('izin'), [sec,seconds]=useState(0)
  useEffect(()=>{
    let closed=false,stream
    async function start(){
      try{
        const s=await navigator.mediaDevices.getUserMedia({audio:false,video:{width:{ideal:1280},height:{ideal:720},frameRate:{ideal:30}}})
        if(closed){s.getTracks().forEach(t=>t.stop());return}
        stream=s;ref.current.srcObject=s
        if(!window.MediaRecorder)throw Error()
        const mimeType=['video/mp4','video/webm;codecs=vp8','video/webm'].find(t=>MediaRecorder.isTypeSupported(t))
        if(!mimeType)throw Error()
        const r=new MediaRecorder(s,{mimeType});recorder.current=r
        let parts=[],size=0
        r.ondataavailable=e=>{parts.push(e.data);size+=e.data.size;if(size>250*1024**2 && r.state==='recording')r.stop()}
        r.onerror=()=>{if(!closed)error('Kamera kaydı kesildi. Yeniden dene.')}
        r.onstop=()=>{if(!closed)onFile(new File(parts,'kayit.'+(mimeType.includes('mp4')?'mp4':'webm'),{type:mimeType}))}
        set('hazır')
      }catch{if(!closed){stream?.getTracks().forEach(t=>t.stop());set('hata');error('Kamera açılamadı. Kamera iznini ve tarayıcının kayıt desteğini kontrol et.')}}
    }
    start()
    return ()=>{closed=true;if(recorder.current?.state==='recording')recorder.current.stop();stream?.getTracks().forEach(t=>t.stop())}
  },[])
  useEffect(()=>{if(state==='kayıt'){const id=setInterval(()=>seconds(s=>s+1),1000);return ()=>clearInterval(id)}},[state])
  return <div className="preview"><video ref={ref} autoPlay playsInline muted/>
    {state==='izin'&&<span className="floating">Kamera izni bekleniyor…</span>}
    {state==='hazır'&&<button type="button" className="floating white" onClick={()=>{recorder.current.start(1000);set('kayıt')}}><span className="record"/>Kaydı başlat</button>}
    {state==='kayıt'&&<button type="button" className="floating white" onClick={()=>recorder.current.stop()}><Square size={15} fill="#d33333" color="#d33333"/>{time(sec)} · Kaydı bitir</button>}</div>
}
function Source({file,setFile,mode,setMode,error}){
  const picker=useRef(), url=useUrl(file)
  const [drag,setDrag]=useState(false)
  function choose(f){
    if(!f)return
    if(!/\.(mp4|avi|mov|webm|mkv)$/i.test(f.name)||!f.size||f.size>250*1024**2){
      error('Desteklenen bir video seç. Dosya boş olmamalı ve 250 MiB sınırını aşmamalı.');setMode('file');return
    }
    setMode('file');error('');setFile(f)
  }
  return <section className="panel source">
    <div className="row"><h2><Film/>Video kaynağı</h2>
      {!file&&<div className="switch">{[['file',Upload,'Yükle'],['cam',Camera,'Kamera']].map(([m,Icon,name])=>
        <button type="button" key={m} aria-pressed={mode===m} onClick={()=>{error('');setMode(m)}}><Icon/>{name}</button>)}</div>}
      {file&&<button type="button" className="link" onClick={()=>{setFile(null);error('')}}><X/>Kaldır</button>}
    </div>
    {file?<div className="preview"><video key={url} src={url||undefined} controls playsInline/><div className="filename"><span>{file.name}</span> · {(file.size/1048576).toFixed(1)} MB <a href={url} download={file.name} title="Videoyu kaydet"><Download/></a></div></div>:
      mode==='cam'?<CameraInput onFile={choose} error={error}/>:<div className={'drop '+(drag?'over':'')} onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);choose(e.dataTransfer.files[0])}}>
        <Track/><div className="uploadicon"><CloudUpload size={34}/></div>
        <strong>Videonu buraya sürükle</strong>
        <span>MP4, MOV, AVI, WebM, MKV · En fazla 250 MB</span>
        <button className="white" type="button" onClick={()=>picker.current.click()}><FolderOpen/>Dosya seç</button>
        <input ref={picker} type="file" hidden accept=".mp4,.mov,.webm,.mkv,.avi" onChange={e=>{choose(e.target.files[0]);e.target.value=''}}/>
      </div>}
  </section>
}
function Settings({test,opts,change,busy,stamp}){
  const input=(name,label,placeholder,type='text')=><label>{label}<input type={type} placeholder={placeholder} value={opts[name]||''} onChange={e=>change(name,e.target.value)}/></label>
  const select=(name,label,items)=><label>{label}<span className="select"><select value={opts[name]} onChange={e=>change(name,e.target.value)}>
    {items.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select><ChevronDown/></span></label>
  return <section className="panel settings">
    <h2><SlidersHorizontal/>Test ayarları</h2>
    <label>Toplam mesafe{['spider','mekik'].includes(test)&&' (isteğe bağlı)'}<span className="distance">
      <input type="number" min=".01" step="any" required={test==='sprint'} value={opts.mesafe} placeholder={test==='mekik'?'Rotaya göre':'Biliniyorsa gir'} onChange={e=>change('mesafe',e.target.value)}/><b>m</b>
    </span></label>
    {test!=='spider'?select('aci','Kamera açısı',[['otomatik','Otomatik algıla'],['yan','Yandan'],['yaklasan','Kameraya doğru']]):input('bas_kare','Çıkış karesi','Otomatik algıla','number')}
    {test==='mekik'&&select('rota','Koşu rotası',[['otomatik','Otomatik algıla'],['5-10-5','5-10-5'],['uyarlama','5 + 5 + 10 + 10']])}
    <details><summary>Gelişmiş ayarlar <ChevronDown/></summary>
      {test!=='spider'&&<>{input('koniler','Koni tabanları',test==='505'?'X1 Y1 X2 Y2':'X1 Y1 X2 Y2 X3 Y3')}{input('kutu','Sporcu kutusu','X Y genişlik yükseklik')}</>}
      {input('kareler','Olay kareleri',({spider:'Çıkış ve 5 alış / bırakma çifti',mekik:'Çıkış, dönüşler ve bitiş',sprint:'Çıkış, orta ve bitiş',505:'Giriş, dönüş ve çıkış'})[test])}
      <label>Kare zamanları<input type="file" accept=".json" onChange={e=>stamp(e.target.files[0])}/></label>
    </details>
    <button type="submit" className="primary" disabled={busy}>{busy?<><LoaderCircle className="spin"/>Analiz ediliyor…</>:<>Analizi başlat<ArrowRight/></>}</button>
  </section>
}
