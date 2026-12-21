import {Gate,Account,UsersPage,Home} from './Access'
import {Job,Tools} from './Sunum'
import {salon,labels,Sample,CourseFields,Sections} from './Salon'
import {usePlayback,PlaybackStatus,useCheck,Quality,Preview} from './Check'
import React,{useEffect,useState,useRef} from 'react'
import {Mark, Replay} from './Review'
import Pist from './Pist'
import {createRoot} from 'react-dom/client'
import Progress,{course} from './Progress'
import {Activity,History,Users,BookOpen,Video,Upload,CloudUpload,Camera,SlidersHorizontal,
  ArrowRight,ArrowLeft,ChevronDown,ChevronRight,Check,FolderOpen,X,Download,
  Timer,Gauge,Route,TriangleAlert,LoaderCircle,Play,Square,RefreshCw,Film,Expand,FileText} from 'lucide-react'

const tests={
  sprint:['Sprint','Doğrusal hız','Üç koniyi eşit aralıkla diz veya pistte mesafesi bilinen iki enine çizgiyi kullan. Pistte aynı kulvarın dört köşesi görünsün.'],
  '505':['505','Çeviklik','Kırmızı geçiş konisini ve sarı dönüş konisini kadraja al. Sporcu kapıdan geçmeden önce kayda başla.'],
  mekik:['Mekik','Yön değişimi','Üç eşit aralıklı koniyi göster. 5-10-5 için ortadan, dört bölümlü uyarlama için uçtan başla.'],
  spider:['Tenis Spider','Yön koşusu / koni','Yön koşusunda beş hedefe sırayla git ve her seferinde merkeze dön. İlk çıkıştan önce kayda başla. Koni taşıma için beş sarı veya kırmızı koniyi ayrı ayrı göster.']
}
for(const [id,item] of Object.entries(salon))tests[id]=[item.title,item.brief,item.guide]
tests.serbest=['Serbest ölçüm','İki veya daha fazla an seç','Başlangıç, ara geçiş ve bitişleri sırayla işaretle. 2–20 kare seçebilirsin.']
const order=['sprint','505','mekik','spider',...Object.keys(salon),'serbest']
const foot={sag:'Sağ',sol:'Sol'}
const angles={otomatik:'Otomatik algıla',yan:'Yandan',yaklasan:'Kameraya doğru',uzaklasan:'Kameradan uzaklaşan',capraz:'Çapraz'}
const angleHelp={
  otomatik:'Koni dizilimine göre yöntem seçilir. Sonuçta kullanılan açıyı görebilirsin.',
  yan:'Koşu hattını tam yandan çek. Konilerin tabanları görüntüde yaklaşık aynı yükseklikte olmalı.',
  yaklasan:'Sporcu ilk bölümde kameraya yaklaşmalı. Ayakkabılar zeminden ayırt edilebilmeli.',
  uzaklasan:'Sporcu ilk bölümde kameradan uzaklaşmalı. Ayaklar ve koniler kadrajda kalmalı.',
  capraz:'Koniler hem yatayda hem derinlikte ayrılmalı. Koşu yönü görüntüden belirlenir.'
}
const num=n=>Number(n).toLocaleString('tr-TR',{minimumFractionDigits:2, maximumFractionDigits:2})
const time=n=>String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0')
const nameOf=p=>[p.ad,p.takim].filter(Boolean).join(' · ')
const jsonBody=(method,value)=>({method,headers:{'Content-Type':'application/json'},body:JSON.stringify(value)})
async function readApi(url,options){
  const response=await fetch(url,options)
  if(response.status===204)return
  const r=await response.json().catch(()=>({detail:'Sunucu yanıtı okunamadı.'}))
  if(!response.ok)throw Object.assign(Error(typeof r.detail==='string'?r.detail:'Girilen bilgileri kontrol et.'),{status:response.status})
  return r
}
function AthleteSelect({profiles,value,onChange,filter=false}){
  return <label>Sporcu<span className="select"><select value={value} onChange={e=>onChange(e.target.value)}>
    {filter&&<option value="all">Tüm sporcular</option>}
    <option value="">{filter?'Atanmamış ölçümler':'Sporcu seçilmedi'}</option>
    {profiles.map(p=><option key={p.id} value={p.id}>{nameOf(p)}</option>)}
  </select><ChevronDown/></span></label>
}
function Profiles({profiles,save,start,history,busy}){
  const [edit,setEdit]=useState(null)
  async function submit(e){
    e.preventDefault()
    const form=e.currentTarget
    const values=Object.fromEntries(new FormData(form))
    for(const key of ['yas','boy_cm','kilo_kg'])if(values[key]==='')delete values[key]
    if(await save(edit?.id,jsonBody(edit?'PUT':'POST',values))){
      form.reset();setEdit(null)
    }
  }
  return <>
    <h1>Sporcular</h1><p className="sub">Sporcu ekle, ölçümlerini incele veya yeni bir analiz başlat.</p>
    <div className="columns athletes">
      <section className="panel">
        <h2><Users/>Kayıtlı sporcular ({profiles.length})</h2>
        {!profiles.length&&<p>Henüz sporcu eklenmedi.</p>}
        {profiles.map(p=><article key={p.id}>
          <strong>{nameOf(p)}</strong>
          <p>{p.adet} ölçüm{p.son?' · Son ölçüm '+new Date(p.son).toLocaleDateString('tr-TR'):''}</p>
          <div className="actions">
            <button disabled={busy} onClick={()=>start(p.id)}>Analiz başlat</button>
            <button disabled={busy} onClick={()=>history(p.id)}>Ölçümler ve gelişim</button>
            <button disabled={busy} onClick={()=>{setEdit(p);document.querySelector('#profile').scrollIntoView()}}>Düzenle</button>
            <button disabled={busy} className="remove" onClick={async()=>{
              if(confirm(nameOf(p)+' profili silinsin mi? Raporlar atanmamış olarak kalacak.') &&
                await save(p.id,{method:'DELETE'}) && edit?.id===p.id)setEdit(null)
            }}>Sil</button>
          </div>
        </article>)}
      </section>
      <form className="panel" id="profile" key={edit?.id||'add'} onSubmit={submit}>
        <fieldset disabled={busy}>
          <h2>{edit?'Profili düzenle':'Yeni sporcu'}</h2>
          <label>Ad soyad<input name="ad" required maxLength={80} defaultValue={edit?.ad}/></label>
          <label>Takım (isteğe bağlı)<input name="takim" maxLength={80} defaultValue={edit?.takim}/></label>
          <label>Branş<input name="brans" maxLength={80} defaultValue={edit?.brans||''}/></label>
          {[['yas','Yaş',120],['boy_cm','Boy (cm)',300],['kilo_kg','Kilo (kg)',600]].map(([key,title,max])=>
            <label key={key}>{title} (isteğe bağlı)<input type="number" min={key==='yas'?1:.01} step={key==='yas'?1:'any'} max={max} name={key} defaultValue={edit?.[key]??''}/></label>)}
          <button className="primary">{edit?'Değişiklikleri kaydet':'Sporcu ekle'}</button>
          {edit&&<button type="button" className="link" onClick={()=>setEdit(null)}>Vazgeç</button>}
        </fieldset>
      </form>
    </div>
  </>
}
function Directions({r}){
  return <section className="panel directions">
    <h2>Merkezden hedefe ve geri</h2>
    <p>{r.rota} · Yakın ve uzak, kameraya göre adlandırılır.</p>
    {r.ilk_donus_s!=null&&<p>İlk hedefin yalnızca dönüşü ölçüldü · {num(r.ilk_donus_s)} sn. Toplama dahil edilmedi.</p>}
    <table><thead><tr><th>Yön</th><th>Gidiş</th><th>Dönüş</th><th>Toplam</th></tr></thead>
    <tbody>{r.turlar.map(k=><tr key={k.tur}>
      <th>{k.yon}{k.tek_yon_m&&<small>{k.tek_yon_m} m tek yön</small>}</th>
      {[[k.gidis_s,k.gidis_m_s],[k.donus_s,k.donus_m_s],[k.tur_s,k.ortalama_m_s]].map(([s,v],i)=>
        <td key={i}>{num(s)} sn{v!=null&&<small>{num(v)} m/s</small>}</td>)}
    </tr>)}</tbody></table>
    <p>En kısa tur · <b>{r.en_kisa}</b> · En uzun tur · <b>{r.en_uzun}</b></p>
    <small>Tur sürelerine yön değiştirme de dahildir. Hedef uzaklıkları farklıysa süre tek başına hız karşılaştırması sağlamaz.</small>
  </section>
}

function Reopen({data,attach,busy}){
  const [checking,check]=useState(false)
  const [message,warn]=useState('')
  const active=useRef(true)
  useEffect(()=>{active.current=true;return ()=>{active.current=false}},[])
  async function verify(e){
    const video=e.target.files[0]
    e.target.value=''
    if(!video)return
    if(video.size>250*1024**2){warn('Video 250 MiB sınırını aşıyor.');return}
    check(true);warn('')
    try{
      const hash=await crypto.subtle.digest('SHA-256',await video.arrayBuffer())
      const value=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')
      if(value!==data.video_ozeti)warn('Bu video ölçümle eşleşmiyor. Özgün dosyayı seç.')
      else if(active.current)attach(video)
    }catch{warn('Dosya doğrulanamadı. Özgün videoya erişimi kontrol et.')}
    finally{check(false)}
  }
  return <section className="panel reopen">
    <h2><Film/>Takip videosunu aç</h2>
    <p>Kareleri incelemek ve düzeltmek için {data.sonuc.video} dosyasını yeniden seç. İçeriği bu cihazda doğrulanır.</p>
    <input aria-label="Özgün videoyu seç" type="file" disabled={busy||checking} onChange={verify} accept="video/*,.mkv,.avi"/>
    {checking&&<p role="status">Video doğrulanıyor…</p>}
    {message&&<p role="alert" className="notice error">{message}</p>}
  </section>
}

function Result({athlete,remove,trash,play,correct,file,data,back,profiles,assign,busy,attach,open}){
  const current=data.sporcu?.id||''
  const [owner,setOwner]=useState(current)
  const {sonuc:r,dosyalar:files}=data
  const splits=r.sicramalar?r.sicramalar.map(k=>[k.tekrar+'. sıçrama',k.yukseklik_cm]):r.iki_kare?[['Seçilen aralık',r.sure_s]]:r.turlar?.map(t=>[t.yon||t.tur+'. tur',t.tur_s])||r.bolumler?.map(t=>[t.ad||t.bolum+'. bölüm',t.sure_s])||
    (r.test==='505'?[['Gidiş',r.gidis_s],['Dönüş',r.donus_s]]:[['İlk yarı',r.ilk_yari_s],['İkinci yarı',r.ikinci_yari_s]])
  const max=Math.max(...splits.map(s=>s[1]))
  const m=r.mesafe_m||r.nominal_mesafe_m
  return <>
    <button className="link" disabled={busy} onClick={back}><ArrowLeft/>Geri dön</button>
    <button className="link" disabled={busy} onClick={()=>window.print()}>Yazdır / PDF</button>
    {!athlete&&<button className="link" disabled={busy} onClick={remove}>{trash?'Tüm sürümleri geri al':'Çöp kutusuna taşı'}</button>}
    {data.sporcu&&<p>{nameOf(data.sporcu)}</p>}
    {r.kare_adimi_s>0&&<p>Geçişte bir kare yaklaşık {Math.round(1000*r.kare_adimi_s)} ms. İşaretleri kare kare kontrol et.</p>}
    {r.ters_parkur&&<p>Ters yönde koşu algılandı. Sağ ve sol etiketleri standart parkura göredir.</p>}
    {r.salon_sabitleme&&<p>Kamera kayması için düzeltme uygulandı.</p>}
    <div className="title"><h1>{tests[r.test][0]} sonucu</h1></div>
    <p className="sub">{r.video} · {r.zaman_kaynagi}{r.ortalama_fps?' · '+num(r.ortalama_fps)+' FPS':''}</p>
    {(data.onceki||data.sonraki)&&<section className="quality versions">
      <strong>{data.sonraki?'Önceki sürüm · Gelişim hesabına katılmaz':'Düzeltilmiş ölçüm'}</strong>
      {data.onceki&&<button className="link" disabled={busy} onClick={()=>open(data.onceki)}>Önceki sürümü aç</button>}
      {data.sonraki&&<button className="link" disabled={busy} onClick={()=>open(data.sonraki)}>Sonraki sürümü aç</button>}
    </section>}
    {r.guvenilirlik&&<div className="quality"><strong>Teknik değerlendirme · {r.guvenilirlik}</strong>
      <p>Görüntü, zaman ve takip kontrollerine dayanır. Geçiş anlarını ayrıca doğrula.</p></div>}
    {r.referans_s!=null&&<section className="panel comparison"><h2>Kronometre karşılaştırması</h2>
      <p>Referans {r.referans_s.toLocaleString('tr-TR')} sn · Mutlak fark {r.mutlak_fark_s.toLocaleString('tr-TR',{minimumFractionDigits:2,maximumFractionDigits:3})} sn · %{num(r.yuzde_fark)}</p>
      <small>Elle tutulan sürede tepki payı olabilir.</small></section>}
    {r.takip_kapsami!=null&&<p>Geçişler arasında takip yapılan kareler · %{Math.round(100*r.takip_kapsami)}</p>}
    {r.pist_cizgileri&&<div className="angleInfo"><Film/>{r.yontem} · {r.kareler.join(' / ')} · {r.fps} FPS</div>}
    {r.uyarilar?.map(msg=><p key={msg} className="notice" role="alert">{msg}</p>)}
    {r.test==='505'&&<p className="notice">Destek ayağı · {foot[r.destek_ayagi]||'Belirlenemedi'} · {r.ayak_kaynagi||'Belirsiz'}</p>}
    {r.pist_kayma_px!=null&&<p className="notice">Pist sabitleme açık · En büyük düzeltme {num(r.pist_kayma_px)} piksel. Geçişleri videoda kontrol et.</p>}
    {r.pist_cizgileri&&r.kamera_kontrolu===false&&<p className="notice" role="alert">Arka planda yeterli nokta bulunamadı. Sabitleme yapılamadı. Kamera hareket ettiyse bu ölçümü kullanma.</p>}
    {r.aci&&<div className="angleInfo"><Camera/><span>
      <b>{r.aci_secimi==='otomatik'?'Otomatik seçim':'Kamera açısı'} · {angles[r.aci]||r.aci}</b>
      {r.aci==='capraz'&&r.yon&&' · '+angles[r.yon]}
      {r.yontem&&<small>Ölçüm yöntemi · {r.yontem}</small>}
    </span></div>}
    {!athlete&&<fieldset className="ownership" disabled={busy||trash||!!data.sonraki}>
      <AthleteSelect profiles={profiles} value={owner} onChange={setOwner}/>
      <button className="primary" disabled={owner===current} onClick={()=>assign(owner)}>Atamayı kaydet</button>
    </fieldset>}
    {r.salon&&r.test!=='serbest'&&<Sections r={r}/>}
    {r.spider_mod==='yon'&&<Directions r={r}/>}
    <div className="stats">{(r.sicramalar?[[Activity,'En iyi sıçrama',num(r.en_iyi_cm),'cm'],[Gauge,'Ortalama',num(r.ortalama_cm),'cm'],[Timer,'En uzun uçuş',r.sure_s.toLocaleString('tr-TR',{minimumFractionDigits:3,maximumFractionDigits:3}),'sn']]:[[Timer,r.spider_mod==='yon'?r.turlar.length+' tam tur':'Toplam süre',num(r.sure_s??r.toplam_s),'sn'],[Gauge,'Ortalama hız',r.ortalama_m_s?num(r.ortalama_m_s*3.6):'—','km/sa'],[Route,'Mesafe',m??'—','m']]).map(([Icon,label,v,u])=>
      <div key={label} className="panel"><h2><Icon/>{label}</h2><strong>{v} <small>{v!=='—'?u:''}</small></strong></div>)}</div>
    <div className="columns">
      <section className="panel"><h2><Activity/>{r.sicramalar?'Sıçrama yükseklikleri':'Bölüm süreleri'}</h2>
        {splits.map(([name,v])=><div className="bar" key={name}><div className="row"><b>{name}</b>{num(v)} {r.sicramalar?'cm':'sn'}</div><div><i style={{width:v/max*100+'%'}}/></div></div>)}
      </section>
      <section className="panel"><h2><Download/>Raporlar</h2>
        {Object.entries(files).map(([name,url])=><a className="report" key={name} href={url} download={name}><FileText/>{name}<Download/></a>)}
      </section>
    </div>
    {!athlete&&!trash&&!file&&!data.sonraki&&data.video_ozeti&&files['iz.json']&&<Reopen {...{data,attach,busy}}/>}
    {!athlete&&!file&&!data.video_ozeti&&!r.video.startsWith("Kurgusal deneme")&&<p className="hint">Bu eski kayıtta video doğrulama bilgisi yok. Düzeltmek için özgün videoyu yeni analizde aç.</p>}
    {file&&<PlaybackStatus play={play}/>}
    {file&&play.url&&files['iz.json']&&<Replay key={data.id+play.url} {...{play,r,correct,busy}} src={files['iz.json']}/>}
    {files['gecisler.jpg']&&<section className="panel gallery"><div className="row"><h2><Film/>Kontrol kareleri</h2><a href={files['gecisler.jpg']} target="_blank" rel="noreferrer"><Expand/>Büyüt</a></div>
      <p>Sonuçlar video üzerinden tahmin edildi. Geçiş anlarını görüntülerle karşılaştır.</p>
      <img src={files['gecisler.jpg']} alt="Analizde seçilen kareler"/></section>}
  </>
}

function downloadRows(rows){
  function cell(v){
    if(typeof v==='number')return String(v).replace('.',',')
    let s=String(v??'')
    if(/^\s*[=+@-]/.test(s))s="'"+s
    return '"'+s.replaceAll('"','""')+'"'
  }
  const lines=[['İlk analiz','Sporcu','Takım','Test','Dosya','Süre (sn)','Mesafe (m)','Kalite','Ölçüm kodu']]
  for(const r of rows)lines.push([new Date(r.deneme_tarihi??r.tarih).toLocaleString('tr-TR'),
    r.ad,r.takim,course(r,tests),r.video,+r.sure.toFixed(4),r.mesafe_m,r.kalite,r.id])
  const data=lines.map(row=>row.map(cell).join(';')).join('\r\n')
  const url=URL.createObjectURL(new Blob(['\ufeff',data],{type:'text/csv;charset=utf-8'}))
  const a=document.createElement('a')
  a.href=url;a.download='tempo-olcumler.csv';a.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}

function App({user,logout}){
  const athlete=user.rol==='sporcu'
  const demo=user.rol==='demo'
  const [test,pick]=useState('sprint'),[opts,update]=useState(defaults('sprint'))
  const [file,setFile]=useState(null),[mode,setMode]=useState('file')
  const [pistChoice,setPist]=useState(null)
  const [track,setTrack]=useState(null)
  const [page,setPage]=useState('home'), [result,setResult]=useState(null)
  const [job,setJob]=useState(null),[trash,setTrash]=useState(false)
  const [busy,setBusy]=useState(false),[error,showError]=useState(''),[online,setOnline]=useState(null)
  const [past,setPast]=useState([]),[profiles,setProfiles]=useState([])
  const [selected,choose]=useState(''),[filter,filterBy]=useState(user.sporcu_id||'all')
  const [revision,refresh]=useState(0)
  useEffect(()=>{
    let active=true
    readApi('/api/sporcular').then(rows=>{
      if(!active)return
      setProfiles(rows)
      choose(id=>rows.some(p=>p.id===id)?id:'')
    }).catch(()=>{if(active)showError('Sporcu listesi yüklenemedi.')})
    if((page==='home'||page==='history')&&!result){
      setPast(null)
      readApi('/api/gecmis'+(trash?'?silinen=true':'')).then(rows=>{if(active)setPast(rows)})
        .catch(()=>{if(active){setPast([]);showError('Geçmiş yüklenemedi.')}})
    }
    return ()=>{active=false}
  },[page,result,revision,trash])
  const [query,search]=useState(''),[kind,chooseKind]=useState(''),[quality,limitQuality]=useState('')
  const visible=past?.filter(row=>
    (filter==='all'||(row.sporcu_id||'')===filter)&&(!kind||row.test===kind)&&
    (!quality||(quality==='usable'?row.kalite!=='Yetersiz':row.kalite===quality))&&
    [row.video,nameOf(row),course(row,tests)].join(' ').toLocaleLowerCase('tr-TR').includes(query.trim().toLocaleLowerCase('tr-TR')))
  const active=visible?.filter(row=>!row.sonraki)
  const dialog=useRef()
  const info=useCheck(file,test)
  const spiderMode=opts.spider_mod||info?.spider_mod||'koni'
  const drill=test==='spider'&&spiderMode==='yon'
  const manual=!!opts.iki_kare
  const pist=!manual&&(pistChoice??Boolean(info?.dubalar?.length))
  function resetTrack(){setTrack(null);setPist(null)}
  const play=usePlayback(file)
  const [attached,attach]=useState(null)
  const reviewFile=page==='new'?file:attached
  const reviewPlay=usePlayback(attached)
  function correct(frames){
    const data=new FormData()
    data.set('video',reviewFile)
    data.set('onceki',result.id)
    data.set('kareler',frames.join(' '))
    request('/api/analiz/'+result.sonuc.test,{method:'POST',body:data})
  }
  useEffect(()=>{
    const ping=()=>fetch('/api/testler').then(r=>setOnline(r.ok)).catch(()=>setOnline(false))
    ping();const timer=setInterval(ping,30000);return ()=>clearInterval(timer)
  },[])
  function navigate(p){
    setPast(null)
    if(p!=='history'){setTrash(false);search('');chooseKind('');limitQuality('')}
    attach(null);setMode('file');showError('');setResult(null);setPage(p);window.scrollTo(0,0)
  }
  async function request(url,options,profile=false){
    setBusy(true);showError('')
    try{
      if(options?.body instanceof FormData&&crypto.randomUUID){
        const id=crypto.randomUUID()
        options.body.set('islem',id)
        setJob(id)
      }
      const r=await readApi(url,options)
      if(profile){refresh(n=>n+1);return true}
      setPast(null);setResult(r);window.scrollTo(0,0)
    }catch(e){
      showError(e instanceof TypeError?'Sunucuya ulaşılamadı. Yerel sunucuyu kontrol et.':e.message)
      if(!result&&url.startsWith('/api/analiz/')&&e.status===422){
        const picker=document.querySelector('.markEvents')
        if(picker){picker.open=true;picker.scrollIntoView({block:'center'})}
      }
    }
    finally{setJob(null);setBusy(false)}
  }
  function submit(e){
    e.preventDefault()
    if(file&&!info){showError('Video ön kontrolünün tamamlanmasını bekle.');return}
    if(!file){showError(mode==='cam'?'Önce kaydı tamamla.':'Önce bir video seç veya kamera kaydı al.');return}
    if(!pist&&opts.koniler?.trim()&&opts.koniler.trim().split(/\s+/).length!==(test==='505'?4:6)){
      showError('Koni seçimini tamamla veya temizle.');return
    }
    if(test==='serbest'&&!opts.kareler?.trim()){showError('En az iki kare seç.');return}
    if(!pist&&!manual&&opts.kareler?.trim()){
      const seq=opts.kareler.trim().split(/[\s,]+/).map(Number)
      const counts=test==='serbest'?Array.from({length:19},(_,i)=>i+2):test==='cmj'?[2,4,6,8,10,12,14,16,18,20]:salon[test]?[labels(test).length]:opts.count?[opts.count]:test==='spider'?(drill?[9,11]:[11]):test==='mekik'?
        (opts.rota==='otomatik'?[4,5]:[opts.rota==='uyarlama'?5:4]):[3]
      if(!counts.includes(seq.length)||seq.some((n,i)=>!Number.isInteger(n)||n<0||n>=info.t?.length||i&&n<=seq[i-1])){
        showError('Olay seçimini tamamla. Artan sırada '+counts.join(' veya ')+' kare gerekli.');return
      }
      if(test==='sprint'&&!opts.koniler?.trim()){
        showError('Koni seç ile çıkış, orta ve bitişi işaretle veya iki kare ölçümünü seç.');return
      }
    }
    const data=new FormData()
    data.append('video',file)
    if(opts.iskelet&&(pist||manual))data.set('iskelet','true')
    if(opts.referans&&(pist||manual))data.append('referans',opts.referans)
    if(selected)data.append('sporcu_id',selected)
    if(manual){
      if(!(opts.finish>opts.start)){showError('Çıkış ve bitişi sırayla işaretle.');return}
      data.set('iki_kare','true')
      data.set('kareler',opts.start+' '+opts.finish)
      if(opts.mesafe)data.set('mesafe',opts.mesafe)
      request('/api/analiz/sprint',{method:'POST',body:data})
      return
    }
    if(pist){
      if(!play.url||!info||info.degisken){showError('Pist seçimi için sabit FPS kontrolünü bekle veya sabit FPS ile çekilmiş video kullan.');return}
      const form=new FormData(e.currentTarget)
      if(form.get('pist').split(' ').length!==8||(!form.has('pist_otomatik')&&form.get('kareler').split(' ').length!==3)){
        showError('Dört pist noktasını seç. Elle ölçümde üç geçiş karesi de gerekli.');return
      }
      for(const key of ['pist','pist_fps','kosu_hatti','pist_onay','kareler','pist_otomatik'])if(form.has(key))data.append(key,form.get(key))
      data.append('mesafe',opts.mesafe)
      request('/api/analiz/sprint',{method:'POST',body:data})
      return
    }
    const stamp=e.currentTarget.elements.zaman.files[0]
    if(stamp){
      data.append('zaman',stamp)
      if(e.currentTarget.elements.zaman_onay?.checked)data.append('zaman_onay','true')
    }
    for(const [key,value] of Object.entries(opts)) if(value!==''&&key!=='count')data.append(key,value)
    if(opts.kareler?.trim()){
      data.delete('bas_kare')
      data.delete('kutu')
    }
    if(test==='spider'){
      data.set('spider_mod',spiderMode)
      if(drill)data.delete('mesafe')
      else for(const key of ['ters','yon_metre'])data.delete(key)
    }
    request('/api/analiz/'+test,{method:'POST',body:data})
  }
  return <>
    <header><div className="wrap head">
      <button className="brand" aria-label="Tempo" disabled={busy} onClick={()=>navigate('home')}>
        <svg viewBox="240 76 888 760" aria-hidden="true"><use href="#tempo-logo"/></svg>
        <svg viewBox="185 852 972 284" aria-hidden="true"><use href="#tempo-logo"/></svg>
      </button>
      <nav>{[['home',Gauge,'Panel'],...(athlete?[]:[['new',Activity,'Yeni analiz'],['profiles',Users,'Sporcular']]),['history',History,'Geçmiş']].map(([key,Icon,label])=>
        <button key={key} disabled={busy} aria-current={page===key?'page':undefined} onClick={()=>{filterBy(user.sporcu_id||'all');navigate(key)}}><Icon/>{label}</button>)}</nav>
      <div className={'status '+(online?'ok':'')}><i/>{online===null?'Bağlanıyor':online?'Sistem hazır':'Çevrimdışı'}</div>
      <Account {...{user,logout,busy,navigate}}/>
    </div></header>
    <main className="wrap">
      {demo&&<p className="demoStrip">Demo oturumu · Kurgusal sporcular ve geçici ölçümler. Çıkışta silinir.</p>}
      {result?<Result athlete={athlete} trash={trash} remove={async()=>{
        if(!trash&&!window.confirm('Bu deneme ve tüm düzeltmeleri çöp kutusuna taşınsın mı?'))return
        if(await request('/api/analiz/'+result.id+'/cop?sil='+!trash,{method:'PUT'},true))navigate('history')
      }} key={result.id} play={page==='new'?play:reviewPlay} correct={correct} file={reviewFile}
        attach={video=>attach(video)} open={id=>{attach(null);setPage('history');request('/api/analiz/'+id)}} data={result} back={()=>navigate(page)} {...{profiles,busy}}
        assign={id=>request('/api/analiz/'+result.id+'/sporcu',jsonBody('PUT',{sporcu_id:id||null}))}/>:
      page==='home'?<Home {...{user,profiles,tests,navigate,busy}} rows={past} open={id=>request('/api/analiz/'+id)}/>:
      page==='users'||page==='password'?<UsersPage key={page} user={user} profiles={profiles} password={page==='password'}/>:
      page==='profiles'?<Profiles {...{profiles,busy}} save={(id,options)=>request('/api/sporcular'+(id?'/'+id:''),options,true)}
        start={id=>{choose(id);navigate('new')}} history={id=>{filterBy(id);navigate('history')}}/>:page==='history'?<>
        {!athlete&&<Tools admin={user.rol==='yonetici'} trash={trash} toggle={()=>{setPast(null);setTrash(!trash);filterBy('all');search('');chooseKind('');limitQuality('')}} rows={past||[]} tests={tests}/>}
        <h1>{trash?'Silinen ölçümler':'Analiz geçmişi'}</h1><p className="sub">{active?active.length+' ölçüm'+(visible.length>active.length?' · '+(visible.length-active.length)+' önceki sürüm':''):'Yükleniyor…'}</p>
        {!athlete&&<AthleteSelect profiles={profiles} value={filter} onChange={filterBy} filter/>}
        <div className="filters">
          <label>Ara<input type="search" value={query} placeholder="Dosya, sporcu veya takım" onChange={e=>search(e.target.value)}/></label>
          <label>Test<select value={kind} onChange={e=>chooseKind(e.target.value)}>
            <option value="">Tüm testler</option>{order.map(k=><option value={k} key={k}>{tests[k][0]}</option>)}</select></label>
          <label>Teknik kalite<select value={quality} onChange={e=>limitQuality(e.target.value)}>
            <option value="">Tümü</option><option value="usable">Yetersizleri gizle</option>
            {['Güvenilir','Kontrol gerekli','Yetersiz'].map(q=><option key={q}>{q}</option>)}</select></label>
          <button className="link" disabled={!active?.length} onClick={()=>downloadRows(active)}><Download/>Güncel ölçümleri indir (CSV)</button>
        </div>
        {filter==='all'&&<p className="hint">Gelişim grafiği ve süre karşılaştırması için bir sporcu seç.</p>}
        {filter&&filter!=='all'&&active?.length>0&&<Progress key={filter} rows={active} tests={tests}/>}
        <section className="panel">{visible?.length===0&&<p>Bu seçim için kayıtlı ölçüm yok.</p>}
          {visible?.map(item=><button key={item.id} className="history" disabled={busy} onClick={()=>request('/api/analiz/'+item.id)}>
            <span>{course(item,tests)} · {nameOf(item)||'Atanmamış'}<small>{item.video}{item.kalite?' · '+item.kalite:''}{item.sonraki?' · Önceki sürüm':item.onceki?' · Düzeltilmiş':''}</small></span><small>{new Date(item.tarih).toLocaleString('tr-TR')}</small><b>{item.test==='cmj'?num(100*9.80665*item.sure**2/8)+' cm':num(item.sure)+' sn'}</b><ChevronRight/></button>)}
        </section></>:<>
        <div className="title"><h1>Yeni analiz</h1><button className="guide" onClick={()=>dialog.current.showModal()}><BookOpen/>Çekim rehberi</button></div>
        <p className="sub">Test türünü seç, videonu yükle veya kamerayla kaydet.</p>

        <form onSubmit={submit}><fieldset disabled={busy}>
          <div className="cards">{order.map((id,i)=><button key={id} type="button" aria-pressed={id===test} onClick={()=>{
            if(id===test)return
            if(salon[test]?.file===file?.name||test==='cmj'&&file?.name==='cmj 2.mp4')setFile(null)
            resetTrack();pick(id);update(defaults(id));showError('')
          }}><div><strong>{tests[id][0]}</strong><span>{tests[id][1]}</span></div><Diagram index={i}/>{test===id&&<i><Check size={12} strokeWidth={3}/></i>}</button>)}</div>
          <div className="columns">
            <Source {...{demo,drill,track,setTrack,play,info,file,test,pist,setPist,mode,setMode,error:showError}} opts={opts} update={update} setFile={f=>{resetTrack();if(!f)update(defaults(test));setFile(f);showError('')}}/>
            <Settings drill={drill} spiderMode={spiderMode} pending={file&&(!info||play.pending||(!play.url&&pist))} key={test+Boolean(file)+pist+manual} {...{test,pist,opts,busy,file,profiles,selected,choose,change:(k,v)=>{
              if(k==='aci')showError('')
              if(k==='kareler'||k==='rota'){
                update(({count,...o})=>({...o,[k]:v}));return
              }
              update(o=>k==='spider_mod'?{...defaults(test),spider_mod:v}:{...o,[k]:v})
            }}}/>
          </div>
        </fieldset></form>

      </>}
      {job&&<Job key={job} id={job}/>}
      {error&&<div className="notice error" role="alert"><TriangleAlert/>{error}</div>}
      <footer><span>Tempo · Saha analizi</span><a target="_blank" rel="noreferrer" href="/docs">API belgeleri <ChevronRight/></a></footer>
    </main>
    <dialog ref={dialog}><div className="row"><h2><BookOpen/>Çekim rehberi</h2><button aria-label="Kapat" onClick={()=>dialog.current.close()}><X/></button></div>
      <p>Kamerayı sabitle. Bir sporcu ve tüm koniler kadrajda kalsın. Başlangıçta ve bitişte birer saniye bekle. Normal hızda, iyi ışıkta çek.</p>
      {order.map((id,i)=><p key={id}><Diagram index={i}/><b>{tests[id][0]}</b> · {tests[id][2]}</p>)}
      <p>Videonun yüklenen kopyası işlemden sonra silinir. Rapor ve kontrol kareleri bu bilgisayarda kalır.</p>
    </dialog>
  </>
}
createRoot(document.getElementById('root')).render(<Gate>{(user,logout)=><App {...{user,logout}}/>}</Gate>)
const defaults=t=>salon[t]?{...salon[t].defaults}:({...(t==='505'?{destek:'otomatik'}:{}),mesafe:t==='sprint'?'10':t==='505'?'10':'',aci:'otomatik',rota:'otomatik'})
function Diagram({index}){
  const paths=['M9 43L79 10','M12 37L59 12Q73 6 78 16T70 30L28 49',
    'M42 38L77 19L62 11L8 37L24 46L50 33','M43 42L8 30M43 42L20 14M43 42L44 7M43 42L68 14M43 42L80 30']
  const points=[[[9,43],[44,26],[79,10]],[[12,37],[78,16],[28,49]],[[42,38],[77,19],[8,37]],[[43,42],[8,30],[20,14],[44,7],[68,14],[80,30]]]
  paths.push('M12 46Q44 -28 78 46','M76 12H20L10 44H79L76 12','M42 20H78L10 42','M44 28H77L10 29H44')
  points.push([[12,46],[45,9],[78,46]],[[76,12],[20,12],[10,44],[79,44]],[[42,20],[78,20],[10,42]],[[44,28],[77,28],[10,29]])
  paths.push('M8 45L30 15L58 38L80 10')
  points.push([[8,45],[30,15],[58,38],[80,10]])
  return <svg className="diagram"  viewBox="0 0 90 56" aria-hidden="true">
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
function Source({demo,drill,track,setTrack,play,info,opts,update,file,setFile,mode,setMode,error,test,pist,setPist}){
  const manual=!!opts.iki_kare
  const picker=useRef(), {url,onError}=play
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
    {!demo&&!file&&mode==='file'&&salon[test]&&<Sample key={test} {...{test,choose,error}}/>}
    {file&&<Quality {...{info,pist,drill,manual,test}}/>}
    {file&&test==='sprint'&&<label className="confirm"><input type="checkbox" checked={manual}
      onChange={e=>{update({...defaults(test),mesafe:e.target.checked?'':'10',iki_kare:e.target.checked});error('')}}/>İki kare arasında süre ölç</label>}
    {file&&test==='sprint'&&!manual&&<label className="confirm"><input type="checkbox" checked={pist} onChange={e=>{setPist(e.target.checked);error('')}}/>Pist çizgileriyle kalibre et</label>}
    {file&&<PlaybackStatus play={play}/>}
    {file&&url&&!pist&&!manual&&!salon[test]&&test!=='serbest'&&test!=='spider'&&<Mark key={test} {...{url,opts,update,test,info,onError}}/>}
    {file&&!url?null:pist?(info?<Pist track={track} setTrack={setTrack} info={info} onError={onError} url={url} name={file.name} detected={info.fps}/>:null):file?<Preview key={url} {...{info,url,onError,drill,manual,opts,update,test}}>
      <div className="filename"><span>{file.name}</span> · {(file.size/1048576).toFixed(1)} MB <a href={play.original} download={file.name} title="Videoyu kaydet"><Download/></a></div>
    </Preview>:
      mode==='cam'?<CameraInput onFile={choose} error={error}/>:<div className={'drop '+(drag?'over':'')} onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);choose(e.dataTransfer.files[0])}}>
        <Track/><div className="uploadicon"><CloudUpload size={34}/></div>
        <strong>Videonu buraya sürükle</strong>
        <span>MP4, MOV, AVI, WebM, MKV · En fazla 250 MB</span>
        <button className="white" type="button" onClick={()=>picker.current.click()}><FolderOpen/>Dosya seç</button>
        <input ref={picker} type="file" hidden accept=".mp4,.mov,.webm,.mkv,.avi" onChange={e=>{choose(e.target.files[0]);e.target.value=''}}/>
      </div>}
  </section>
}
function Settings({drill,spiderMode,pending,test,pist,opts,change,busy,file,profiles,selected,choose}){
  const [stamp,setStamp]=useState(null)
  const inputRef=useRef()
  const confirmRef=useRef()
  const input=(name,label,placeholder,type='text')=><label>{label}<input type={type} placeholder={placeholder} value={opts[name]||''} onChange={e=>change(name,e.target.value)}/></label>
  const select=(name,label,items)=><label>{label}<span className="select"><select value={name==='spider_mod'?spiderMode:opts[name]??'false'} onChange={e=>change(name,e.target.value)}>
    {items.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select><ChevronDown/></span></label>
  return <section className="panel settings">
    <h2><SlidersHorizontal/>Test ayarları</h2>
    <AthleteSelect profiles={profiles} value={selected} onChange={choose}/>
    {test==='spider'&&select('spider_mod','Spider türü',[['yon','Yön koşusu'],['koni','Koni taşıma']])}
    {salon[test]?<CourseFields {...{test,opts,change}}/>:drill?<><p className="angleHelp">Merkezden her hedefe gidiş ve geri dönüş ayrı ölçülür. Sırayı kameraya göre seç.</p>
      {select('ters','Hedef sırası',[['false','Yakın yandan uzağa'],['true','Uzak yandan yakına']])}
      <p className="angleHelp">{opts.ters==='true'?'Uzak yan → Uzak çapraz → Ön orta → Yakın çapraz → Yakın yan':'Yakın yan → Yakın çapraz → Ön orta → Uzak çapraz → Uzak yan'}</p>
      {input('yon_metre','Beş tek yön mesafesi (m, isteğe bağlı)','Hedef sırasına göre boşlukla ayır')}
      <small>Mesafe yoksa süreler gösterilir. Başı eksik kayıtta referansı yalnızca tam turlar için gir.</small>
    </>:<label>Toplam mesafe{(opts.iki_kare||['spider','mekik','serbest'].includes(test))&&' (isteğe bağlı)'}<span className="distance">
      <input type="number" min=".01" step="any" required={test==='sprint'&&!opts.iki_kare} value={opts.mesafe} placeholder={test==='mekik'?'Rotaya göre':'Biliniyorsa gir'} onChange={e=>change('mesafe',e.target.value)}/><b>m</b>
    </span></label>}
    <label>{test==='cmj'?'En uzun uçuş referansı':'Referans süre'} (sn, isteğe bağlı)<input type="number" min="0.001" max="86400" step="any" placeholder="Kronometre" value={opts.referans||''} onChange={e=>change('referans',e.target.value)}/></label>
    {opts.iki_kare?<p className="hint">Süre seçilen karelerin video zamanlarından hesaplanır. Yalnızca aradaki gerçek mesafeyi biliyorsan metre gir. Yavaş çekimde gerçek koşu süresini doğrula.</p>:pist?<label className="confirm" key={opts.mesafe}><input type="checkbox" name="pist_onay" value="true" required/>Çıkış, bitiş ve mesafeyi doğruladım. Kamera sabit, kayıt sabit FPS ve gerçek hızda.</label>:<>
    {salon[test]||test==='serbest'?null:test!=='spider'?<>
      {select('aci','Kamera açısı',Object.entries(angles))}
      <p className="angleHelp">{angleHelp[opts.aci]}</p>
    </>:input('bas_kare','Çıkış karesi','Otomatik algıla','number')}
    {test==='505'&&select('destek','Dönüşte destek ayağı',[['otomatik','Otomatik tahmin'],['sag','Sağ'],['sol','Sol']])}
    {test==='mekik'&&select('rota','Koşu rotası',[['otomatik','Otomatik algıla'],['5-10-5','5-10-5'],['uyarlama','5 + 5 + 10 + 10']])}
    <details><summary>Gelişmiş ayarlar <ChevronDown/></summary>
      {!salon[test]&&test!=='serbest'&&test!=='spider'&&<>{input('koniler','Koni tabanları',test==='505'?'X1 Y1 X2 Y2':'X1 Y1 X2 Y2 X3 Y3')}{input('kutu','Sporcu kutusu','X Y genişlik yükseklik')}</>}
      {input('kareler','Olay kareleri',({serbest:'2–20 kare',cmj:'Her sıçrama için ayrılma ve iniş',lateral:'Çıkış ve sekiz geçiş',kombine:'Çıkış, dönüş ve bitiş',shuttle:'Çıkış, sağ, sol, merkez',spider:drill?'Merkez, hedef, merkez… 9 veya 11 kare':'Çıkış ve 5 alış / bırakma çifti',mekik:'Çıkış, dönüşler ve bitiş',sprint:'Çıkış, orta ve bitiş',505:'Giriş, dönüş ve çıkış'})[test])}
      <label>Kare zamanları<input ref={inputRef} name="zaman" type="file" disabled={!file} accept=".json" onChange={e=>{
        setStamp(e.target.files[0]);if(confirmRef.current)confirmRef.current.checked=false
      }}/></label>
      {stamp&&<label className="confirm"><input type="checkbox" name="zaman_onay" ref={confirmRef}/>Süre farkını kontrol ettim. Bu dosyanın zamanlarını kullan.</label>}
    </details>
    {stamp&&<button type="button" className="link stamp" onClick={()=>{inputRef.current.value='';setStamp(null)}}><X/>Zaman dosyasını kaldır · {stamp.name}</button>}
    </>}
    <label className="confirm"><input type="checkbox" checked={!!opts.iskelet} onChange={e=>change('iskelet',e.target.checked)}/>İskelet göster (ek işlem süresi)</label>
    {salon[test]&&!opts.kareler&&<label className="confirm"><input type="checkbox" checked={!!opts.sabitle} onChange={e=>change('sabitle',e.target.checked)}/>Hafif kamera kaymasını düzelt</label>}
    <button type="submit" className="primary" disabled={busy||pending||!!opts.iki_kare&&!(opts.finish>opts.start)}>{busy?<><LoaderCircle className="spin"/>Analiz ediliyor…</>:<>Analizi başlat<ArrowRight/></>}</button>
  </section>
}
