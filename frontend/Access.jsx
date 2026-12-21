import React,{useEffect,useState,useRef} from 'react'
import {ArrowRight,Eye,EyeOff,Play,Pause,LogOut,KeyRound,UserCog,Activity,Users,CalendarDays,ClipboardCheck,ChevronRight} from 'lucide-react'
import Progress,{course} from './Progress'

const roles={yonetici:'Yönetici',antrenor:'Antrenör',sporcu:'Sporcu',demo:'Demo'}
async function api(path,body,method='POST'){
  const res=await fetch('/api/'+path,body===undefined?{}:{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  const value=await res.json()
  if(!res.ok)throw Error(typeof value.detail==='string'?value.detail:'Bilgileri kontrol et. Şifre en az 10 karakter olmalı.')
  return value
}
function Password({name='sifre',label='Şifre',fresh=false}){
  const [show,toggle]=useState(false)
  return <label>{label}<span className="secret">
    <input name={name} type={show?'text':'password'} required minLength={fresh?10:1} maxLength={256}
      autoComplete={fresh?'new-password':'current-password'} placeholder={fresh?'En az 10 karakter':'Şifreni gir'}/>
    <button type="button" aria-label={show?'Şifreyi gizle':'Şifreyi göster'} onClick={()=>toggle(!show)}>{show?<EyeOff/>:<Eye/>}</button>
  </span></label>
}
function Email(){
  return <label>E-posta<input type="email" autoComplete="username" name="email" placeholder="ad@ornek.com" maxLength={254} required/></label>
}

// Loop 5. saniyede başlar. Son 12 kareye karıştırılan ilk yarım saniyeyi tekrar oynatma.
const loopStart=5.5
function TrackArt(){
  const video=useRef(null)
  const [playing,setPlaying]=useState(false)
  function play(){
    video.current.play().catch(()=>setPlaying(false))
  }
  useEffect(()=>{
    const source=video.current
    let resume=!window.matchMedia('(prefers-reduced-motion: reduce)').matches
    function visibility(){
      if(document.hidden){
        resume=!source.paused
        source.pause()
      }else if(resume)play()
    }
    if(!document.hidden && resume)play()
    document.addEventListener('visibilitychange',visibility)
    return ()=>document.removeEventListener('visibilitychange',visibility)
  },[])
  return <div className="accessArt">
    <video ref={video} src="/giris.mp4?v=3" poster="/giris.jpg?v=3" muted playsInline aria-hidden="true"
      onPlay={()=>setPlaying(true)} onPause={()=>setPlaying(false)}
      onEnded={e=>{e.currentTarget.currentTime=loopStart;play()}}/>
    <div className="accessLogo"><svg viewBox="240 76 888 760"><use href="#tempo-logo"/></svg>Tempo</div>
    <div className="accessTitle">
      <span className="eyebrow">SPOR PERFORMANS ANALİZİ</span>
      <h1>Hareketi izle.<br/><em>Gelişimi ölç.</em></h1>
    </div>
    <button className="motion" type="button" aria-label={playing?'Videoyu duraklat':'Videoyu oynat'}
      onClick={()=>playing?video.current.pause():play()}>{playing?<Pause/>:<Play/>}</button>
  </div>
}

export function Gate({children}){
  const [session,set]=useState(null),[error,fail]=useState(''),[busy,wait]=useState(false),[help,explain]=useState(false)
  const user=session?.kullanici,setup=session?.kurulum
  useEffect(()=>{
    let live=true
    async function check(){
      try{
        const data=await api('oturum')
        if(live)set(old=>old?.kullanici?.id===data.kullanici?.id&&old?.kurulum===data.kurulum?old:data)
      }catch{if(live&&!session)fail('Sunucuya ulaşılamadı.')}
    }
    check()
    const timer=setInterval(check,30000)
    window.addEventListener('focus',check)
    return ()=>{live=false;clearInterval(timer);window.removeEventListener('focus',check)}
  },[user?.id])
  async function action(path,body={}){
    wait(true);fail('')
    try{
      const value=await api(path,body)
      if(path==='cikis'){set({kullanici:null,kurulum:setup});set(await api('oturum'))}
      else set({kullanici:value,kurulum:path==='demo'&&setup})
      explain(false)
    }catch(e){fail(e.message)}
    finally{wait(false)}
  }
  if(user)return <React.Fragment key={user.id}>{error&&<p role="alert">{error}</p>}{children(user,()=>action('cikis'))}</React.Fragment>
  if(!session)return <main className="wrap">{error?<button onClick={()=>location.reload()}>Bağlantıyı yeniden dene</button>:'Tempo açılıyor…'}</main>
  return <main className="gate"><section className="accessBox">
    <TrackArt/>
    <form className="sign" onSubmit={e=>{
      e.preventDefault()
      const values=Object.fromEntries(new FormData(e.currentTarget))
      if(setup&&values.sifre!==values.tekrar){fail('Şifreler eşleşmiyor.');return}
      delete values.tekrar
      action(setup?'kurulum':'giris',{...values,hatirla:!!values.hatirla})
    }}>
      <span className="eyebrow">TEMPO / {setup?'İLK KURULUM':'ÜYE GİRİŞİ'}</span>
      <h1>{setup?'Yönetici hesabı oluştur':'Tekrar hoş geldin'}</h1>
      <p>{setup?'Bu bilgisayardaki mevcut arşivi yönetecek ilk hesabı oluştur.':'Sporcu ve test sonuçlarına erişmek için giriş yap.'}</p>
      <fieldset disabled={busy} className="formStack">
        <Email/><Password fresh={setup}/>
        {setup&&<Password name="tekrar" label="Şifreyi doğrula" fresh/>}
        <div className="row"><label className="confirm"><input type="checkbox" name="hatirla"/>Beni hatırla</label>
          {!setup&&<button className="link" type="button" onClick={()=>explain(!help)}>Şifremi unuttum</button>}</div>
        {help&&<p className="quality">Yöneticin Kullanıcılar bölümünden şifreni yenileyebilir. Tek yöneticiysen proje klasöründe PowerShell açıp <code>.\.venv\Scripts\python.exe -m hareket_analizi.oturum</code> komutunu çalıştır.</p>}
        {error&&<p role="alert" className="notice error">{error}</p>}
        <button className="primary">{setup?'Hesabı oluştur':'Giriş yap'}<ArrowRight/></button>
        <button className="demoButton" type="button" onClick={()=>action('demo')}><Play/>Demo olarak giriş yap</button>
      </fieldset>
      <small>Demo ayrı bir arşiv kullanır. Çıkışta demo verileri silinir.</small>
    </form>
  </section></main>
}

export function Account({user,logout,busy,navigate}){
  return <details className="account">
    <summary>{roles[user.rol]} <UserCog/></summary>
    <div className="panel"><b>{user.email}</b>
      {user.rol==='yonetici'&&<button disabled={busy} onClick={e=>{e.currentTarget.closest('details').open=false;navigate('users')}}><Users/>Kullanıcılar</button>}
      {user.rol!=='demo'&&<button disabled={busy} onClick={e=>{e.currentTarget.closest('details').open=false;navigate('password')}}><KeyRound/>Şifremi değiştir</button>}
      <button disabled={busy} onClick={logout}><LogOut/>Çıkış yap</button>
    </div>
  </details>
}

export function UsersPage({user,profiles,password}){
  const [items,list]=useState([]),[role,setRole]=useState('antrenor'),[msg,say]=useState(''),[busy,wait]=useState(false)
  const load=()=>api('hesaplar').then(list).catch(e=>say(e.message))
  useEffect(()=>{if(!password)load()},[password])
  async function save(path,data,method='POST',form){
    wait(true);say('')
    try{
      await api(path,data,method)
      if(!password)await load()
      form?.reset();if(form&&!password)setRole('antrenor')
      say('Değişiklikler kaydedildi.')
    }catch(e){say(e.message)}finally{wait(false)}
  }
  return <><h1>{password?'Şifremi değiştir':'Kullanıcılar'}</h1>
    <p className="sub">{password?'Şifre değiştiğinde diğer oturumların kapatılır.':'Antrenörler tüm ekibi, sporcular yalnızca kendi güncel ölçümlerini görür.'}</p>
    {msg&&<p className="notice" role="status">{msg}</p>}
    <div className="columns people">
      <form className="panel" onSubmit={e=>{
        e.preventDefault()
        const f=e.currentTarget,data=Object.fromEntries(new FormData(f))
        if(data.tekrar!==undefined&&data.tekrar!==data.yeni){say('Şifreler eşleşmiyor.');return}
        delete data.tekrar
        save(password?'parola':'hesaplar',data,password?'PUT':'POST',f)
      }}><fieldset className="formStack" disabled={busy}>
        {password?<><Password name="mevcut" label="Mevcut şifre"/><Password fresh name="yeni" label="Yeni şifre"/><Password fresh name="tekrar" label="Yeni şifre tekrar"/></>:<>
          <h2>Yeni hesap</h2><Email/><Password fresh/>
          <label>Rol<select name="rol" value={role} onChange={e=>setRole(e.target.value)}>
            <option value="antrenor">Antrenör</option><option value="sporcu">Sporcu</option><option value="yonetici">Yönetici</option>
          </select></label>
          {role==='sporcu'&&<label>Sporcu profili<select name="sporcu_id" required defaultValue="">
            <option value="">Profil seç</option>
            {profiles.filter(p=>!items.some(x=>x.sporcu_id===p.id)).map(p=><option key={p.id} value={p.id}>{p.ad} {p.takim}</option>)}
          </select><small>Gerekirse önce Sporcular bölümünden profil ekle.</small></label>}
        </>}
        <button className="primary">{password?'Şifreyi güncelle':'Kullanıcı ekle'}</button>
      </fieldset></form>
      {!password&&<section className="panel"><h2>Hesaplar ({items.length})</h2>
        {items.map(row=><article key={row.id}><b>{row.email}</b>
          <p>{roles[row.rol]} {profiles.find(p=>p.id===row.sporcu_id)?.ad} · {row.etkin?'Aktif':'Kapalı'}</p>
          {user.id!==row.id&&<>
            <button className="link" disabled={busy} onClick={()=>save('hesaplar/'+row.id,{etkin:!row.etkin},'PUT')}>{row.etkin?'Hesabı kapat':'Etkinleştir'}</button>
            <details><summary>Şifreyi yenile</summary><form className="formStack" onSubmit={e=>{
              e.preventDefault();save('hesaplar/'+row.id,Object.fromEntries(new FormData(e.currentTarget)),'PUT',e.currentTarget)
            }}><Password fresh label="Yeni şifre"/><button disabled={busy} className="primary">Yeni şifreyi kaydet</button></form></details>
          </>}
        </article>)}
      </section>}
    </div></>
}

export function Home({user,profiles,rows,tests,navigate,open,busy}){
  const [id,pick]=useState('')
  const athlete=user.rol==='sporcu'
  if(!rows)return <p>Ölçümler yükleniyor…</p>
  const latest=rows.filter(r=>!r.sonraki)
  const today=new Date().toDateString()
  const stats=[[Users,'Sporcu',profiles.length],[Activity,'Toplam ölçüm',latest.length],
    [CalendarDays,'Bugünkü ölçümler',latest.filter(r=>new Date(r.deneme_tarihi??r.tarih).toDateString()===today).length],
    [ClipboardCheck,'Kontrol gerekli',latest.filter(r=>r.kalite==='Kontrol gerekli').length]]
  const selected=id||latest.find(r=>r.sporcu_id)?.sporcu_id||profiles[0]?.id
  const series=latest.filter(r=>r.sporcu_id===selected)
  return <>
    <div className="title"><h1>{athlete?'Performansım':'Genel bakış'}</h1>
      {!athlete&&<button className="primary begin" disabled={busy} onClick={()=>navigate('new')}>Yeni analiz başlat<ArrowRight/></button>}
    </div>
    <p className="sub">{new Date().toLocaleDateString('tr-TR',{day:'numeric',month:'long',year:'numeric'})} · {roles[user.rol]}</p>
    <div className="homeStats">{stats.slice(athlete?1:0).map(([Icon,name,n])=>
      <section className="panel" key={name}><h2><Icon/>{name}</h2><strong>{n}</strong></section>)}</div>
    <div className="homeGrid">
      <section className="panel"><div className="row"><h2>Son ölçümler</h2>
        <button className="link" disabled={busy} onClick={()=>navigate('history')}>Tümünü gör</button></div>
        {!latest.length&&<p>Henüz ölçüm yok.</p>}
        {latest.slice(0,5).map(r=><button key={r.id} disabled={busy} className="homeRecord" onClick={()=>open(r.id)}>
          <span>{r.ad||'Atanmamış'}<small>{course(r,tests)} · {new Date(r.tarih).toLocaleDateString('tr-TR')}</small></span>
          <b>{r.test==='cmj'?(100*9.80665*r.sure**2/8).toFixed(2)+' cm':r.sure.toLocaleString('tr-TR')+' sn'}</b><ChevronRight/></button>)}
      </section>
      <section>{!athlete&&<label className="panel">Gelişimi izlenecek sporcu<select value={selected||''} onChange={e=>pick(e.target.value)}>
        {!profiles.length&&<option value="">Önce sporcu ekle</option>}
        {profiles.map(p=><option key={p.id} value={p.id}>{p.ad} {p.takim}</option>)}</select></label>}
        {series.length?<Progress key={selected} rows={series} tests={tests}/>:<p className="panel">Gelişim için sporcuya ölçüm atanmalı.</p>}</section>
    </div>
  </>
}
