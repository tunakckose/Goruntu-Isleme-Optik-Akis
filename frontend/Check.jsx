import {salon,labels as salonLabels} from './Salon'
import React,{useEffect,useRef,useState} from 'react'

// Yalnızca oynatma için dönüştür. Özgün dosyayı ve zamanları değiştirme.
export function usePlayback(file){
  const [fallback,request]=useState(null)
  const [state,set]=useState(null)
  const useCopy=file&&fallback===file
  useEffect(()=>{
    if(!file){request(null);set(null);return}
    const original=URL.createObjectURL(file)
    const controller=new AbortController()
    let copy
    if(!useCopy)set({file,original,url:original})
    else{
      set({file,original,pending:true})
      const body=new FormData()
      body.append('video',file)
      const format=document.createElement('video').canPlayType('video/mp4; codecs="avc1.42E01E"')?'mp4':'webm'
      fetch('/api/onizleme?bicim='+format,{method:'POST',body,signal:controller.signal})
        .then(async response=>{
          if(!response.ok)throw Error()
          const blob=await response.blob()
          if(controller.signal.aborted)return
          copy=URL.createObjectURL(blob)
          set({file,original,url:copy,converted:true})
        }).catch(()=>{if(!controller.signal.aborted)set({file,original,error:true})})
    }
    return ()=>{
      controller.abort()
      URL.revokeObjectURL(original)
      if(copy)URL.revokeObjectURL(copy)
    }
  },[file,useCopy])
  const current=state?.file===file?state:null
  function onError(){
    if(!current?.url)return
    if(current.converted)set({...current,url:null,error:true})
    else request(file)
  }
  return {...current,onError}
}

export function PlaybackStatus({play}){
  if(play.error)return <p className="notice error" role="alert">Önizleme açılamadı. Özgün dosyayla analiz yapılabilir.</p>
  if(play.pending)return <p className="notice" role="status">Tarayıcı için uyumlu video hazırlanıyor…</p>
  return play.converted?<p className="hint">Sessiz önizleme · Analiz özgün videoyla yapılır.</p>:null
}

export function useCheck(file,test){
  const [state,set]=useState(null)
  useEffect(()=>{
    if(!file){set(null);return}
    const controller=new AbortController()
    const body=new FormData()
    body.append('video',file)
    fetch('/api/on-kontrol/'+test,{method:'POST',body,signal:controller.signal})
      .then(async response=>{
        const data=await response.json()
        if(!response.ok)throw Error(data.detail||'Ön kontrol başarısız.')
        if(!controller.signal.aborted)set({file,test,data})
      }).catch(e=>{if(!controller.signal.aborted)set({file,test,data:{error:e.message}})})
    return ()=>controller.abort()
  },[file,test])
  return state?.file===file&&state?.test===test?state.data:null
}

export function Quality({info,pist,drill,manual,test}){
  if(!info)return <p role="status">Video kontrol ediliyor…</p>
  if(info.error)return <p className="notice error">Ön kontrol yapılamadı · {info.error}</p>
  const missing=!manual&&!drill&&!pist&&info.koniler.length!==info.beklenen
  return <div className="quality">
    <strong>Ön kontrol · {missing&&info.durum==='Güvenilir'?'Kontrol gerekli':info.durum}</strong>
    <p>{info.w} × {info.h} · {+info.fps.toFixed(3)} FPS · {info.t.length} kare</p>
    <p>Kamera · {info.kamera}</p>
    {test==='cmj'&&<p>Ayak ve kalça takibi · {info.fps<50?'Temas anlarını kontrol et. Daha hassas ölçüm için 60 FPS veya üzerini tercih et.':'Ayakların kadrajda kaldığından emin ol.'}</p>}
    {drill&&<p>Yön koşusu · Sporcunun kıyafet rengi ve yön değişimleri izlenir.</p>}
    {test!=='cmj'&&test!=='serbest'&&!manual&&!drill&&!pist&&<p>İlk karede {info.koniler.length} / {info.beklenen} koni {missing?'· Dizilimi kontrol et.':'· Sarı halkaları kontrol et.'}</p>}
    {info.uyarilar.map(s=><p key={s}>• {s}</p>)}
  </div>
}

export function seek(v,t,i){
  if(!v||!v.readyState||i<0||i>=t.length)return
  v.pause()
  const width=i+1<t.length?t[i+1]-t[i]:Math.min(t[i]-t[i-1],v.duration-t[i])
  v.currentTime=t[i]+Math.max(0,width*.25)
}

export function PlaybackRate({video}){
  const [rate,set]=useState(1)
  useEffect(()=>{
    const v=video.current
    if(!v)return
    const sync=()=>set(v.playbackRate)
    v.addEventListener('ratechange',sync)
    return ()=>v.removeEventListener('ratechange',sync)
  },[video])
  return <div className="playRate" role="group" aria-label="Önizleme hızı">
    <span>İzleme hızı</span>
    {[.25,.5,.75,1].map(n=><button type="button" key={n} aria-pressed={rate===n}
      onClick={()=>{video.current.playbackRate=n}}>{n.toLocaleString('tr-TR')}×</button>)}
  </div>
}

export function Steps({video,t,index}){
  return <div className="steps">
    <PlaybackRate video={video}/>
    <input aria-label="Video karesi" type="range" min="0" max={t.length-1} value={index}
      onChange={e=>seek(video.current,t,+e.target.value)}/>
    <div className="row">
      <button className="link" type="button" disabled={!index} onClick={()=>seek(video.current,t,index-1)}>−1 kare</button>
      <b>{index} · {t[index].toFixed(3)} sn</b>
      <button className="link" type="button" disabled={index===t.length-1} onClick={()=>seek(video.current,t,index+1)}>+1 kare</button>
    </div>
  </div>
}

export function useFrame(video,t,url){
  const [index,frame]=useState(0)
  useEffect(()=>{
    frame(0)
    const v=video.current
    if(!v||!t)return
    function sync(time){
      let l=0,h=t.length
      while(l<h){
        const mid=(l+h)>>1
        if(t[mid]<=time+.0001)l=mid+1
        else h=mid
      }
      frame(Math.max(0,l-1))
    }
    let id
    function tick(_,meta){
      sync(v.paused?v.currentTime:(meta?.mediaTime??v.currentTime))
      id=v.requestVideoFrameCallback?v.requestVideoFrameCallback(tick):requestAnimationFrame(tick)
    }
    const settle=()=>sync(v.currentTime)
    v.addEventListener('seeked',settle)
    tick()
    return ()=>{
      v.removeEventListener('seeked',settle)
      if(v.cancelVideoFrameCallback)v.cancelVideoFrameCallback(id)
      else cancelAnimationFrame(id)
    }
  },[t,url])
  return Math.min(index,(t?.length||1)-1)
}

function FramePicker({test,drill,opts,update,index,video,t}){
  const partial=opts.count===9
  const long=opts.count===5
  const marks=opts.kareler?.trim()?opts.kareler.trim().split(/[\s,]+/).map(Number):[]
  const names=['Yakın yan','Yakın çapraz','Ön orta','Uzak çapraz','Uzak yan']
  if(opts.ters==='true')names.reverse()
  const targets=drill&&partial?names.slice(1):names
  const extended=opts.rota==='uyarlama'||opts.rota==='otomatik'&&long
  const labels=test==='serbest'?Array.from({length:20},(_,i)=>(i+1)+'. işaret'):salon[test]?salonLabels(test,test==='cmj'?Math.min(20,2+2*Math.floor(marks.length/2)):6):test==='spider'?['Merkezden çıkış',...targets.flatMap((name,i)=>
    [drill?name:(i+1)+'. alış',drill?(i+1)+'. merkeze dönüş':(i+1)+'. bırakma'])]:
    test==='505'?['Giriş','Dönüş','Çıkış']:
    test==='mekik'?['Çıkış','1. dönüş','2. dönüş',...(extended?['3. dönüş']:[]),'Bitiş']:['Çıkış','Orta','Bitiş']
  const next=labels[marks.length]
  const ordered=!marks.length||index>marks.at(-1)
  function save(seq){
    video.current.pause()
    update(o=>({...o,kareler:seq.join(' '),count:labels.length}))
  }
  return <details className="correct markEvents" open={test==='serbest'||undefined}>
    <summary>Olayları videodan seç</summary>
    {test==='serbest'&&<p>En az iki işaret eklediğinde analizi başlatabilirsin. En fazla 20 işaret seç.</p>}
    {test==='cmj'&&<p>İki ayağın havada olduğu ilk kareyi ayrılma olarak seç. Bir ayağın tekrar yere değdiği ilk kareyi iniş olarak ekle.</p>}
    <p>Olayları sırayla işaretle. Son seçimi geri alabilir veya işaretli kareye dokunarak kontrol edebilirsin.</p>
    {test==='sprint'&&<p>Önce Koni seç ile çıkış, orta ve bitişi sırayla işaretle.</p>}
    {drill&&<label className="confirm"><input type="checkbox" checked={partial} disabled={!!marks.length}
      onChange={e=>update({...opts,count:e.target.checked?9:11})}/>İlk çıkış görünmüyor · İlk merkeze dönüşle başla</label>}
    {test==='mekik'&&opts.rota==='otomatik'&&<label className="confirm"><input type="checkbox" checked={long} disabled={!!marks.length}
      onChange={e=>update({...opts,count:e.target.checked?5:4})}/>Dört bölümlü uyarlama</label>}
    <div className="marked">{marks.map((v,i)=><button key={i} type="button" className="link"
      onClick={()=>seek(video.current,t,v)}>{labels[i]||i+1} · {v}</button>)}</div>
    {test==='cmj'?<p>{Math.floor(marks.length/2)} sıçrama · {marks.length%2?'İniş karesini seç.':'Yeni bir sıçrama ekleyebilir veya tamamladıysan analizi başlatabilirsin.'}</p>:<p aria-live="polite">{marks.length} / {labels.length} · {next?
      ordered?next+' için videoyu durdur.':'Son işaretten daha ileri bir kare seç.':
      marks.length===labels.length?'Seçim tamamlandı.':'Olay sayısını kontrol et.'}</p>}
    {next&&<button type="button" className="primary" disabled={!ordered} onClick={()=>save([...marks,index])}>{next} · {index}. kareyi ekle</button>}
    {!!marks.length&&<div className="row"><button type="button" className="link" onClick={()=>save(marks.slice(0,-1))}>Son işareti geri al</button>
      <button type="button" className="link" onClick={()=>save([])}>Tüm işaretleri temizle</button></div>}
  </details>
}

export function Preview({info,url,children,onError,drill,manual,opts,update,test}){
  const video=useRef()
  const index=useFrame(video,info?.t,url)
  const [selecting,select]=useState(false)
  function focus(e){
    const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(e.currentTarget.getScreenCTM().inverse())
    if(p.x<0||p.y<0||p.x>=info.w||p.y>=info.h)return
    update(o=>({...o,odak:Math.floor(p.x)+' '+Math.floor(p.y)}))
    select(false)
  }

  return <div className="preVideo">
    {salon[test]&&info?.t&&<div className="row">
      <button type="button" className="link" onClick={()=>{seek(video.current,info.t,0);select(!selecting)}}>
        {selecting?'Gövdede bir noktaya tıkla · Vazgeç':opts.odak?'Sporcuyu değiştir':'Sporcu seç'}</button>
      {opts.odak&&<button className="link" type="button" onClick={()=>update(o=>({...o,odak:''}))}>Seçimi kaldır</button>}
    </div>}
    <div className="pistFrame">
      <video ref={video} src={url||undefined} controls playsInline preload="auto" onError={onError}/>
      {salon[test]&&info?.t&&(selecting||opts.odak&&index===0)&&<svg viewBox={'0 0 '+info.w+' '+info.h}
        style={{pointerEvents:selecting?'auto':'none',cursor:'crosshair',zIndex:2}} onClick={focus}>
        {opts.odak&&<circle cx={opts.odak.split(' ')[0]} cy={opts.odak.split(' ')[1]} r={info.w*.018} fill="#00ffb1" stroke="#132"/>}
      </svg>}
      {!manual&&!drill&&info?.t&&index===0&&<svg viewBox={'0 0 '+info.w+' '+info.h} aria-label="Algılanan koniler">
        {info.koniler.map(([x,y],i)=><circle key={i} cx={x} cy={y} r={Math.max(info.w,info.h)*.018}
          stroke="#ffda30" strokeWidth="3" fill="#ffc40044" vectorEffect="non-scaling-stroke"/>)}
      </svg>}
    </div>
    {children}
    {info?.t&&<Steps {...{video,index}} t={info.t}/>}
    {!manual&&info?.t&&<FramePicker key={test+drill} {...{test,drill,opts,update,index,video}} t={info.t}/>}
    {manual&&info?.t&&<div className="quality manual">
      <strong>Videoyu durdurup iki anı işaretle</strong>
      <div className="row">{['Çıkış','Bitiş'].map((label,i)=>
        <button className="link" type="button" key={label} onClick={()=>{
          video.current.pause()
          update(o=>({...o,[i?'finish':'start']:index}))
        }}>{label} olarak seç · {index}</button>)}</div>
      <p>Çıkış {opts.start??'—'} · Bitiş {opts.finish??'—'}{opts.finish>opts.start?
        ' · '+(info.t[opts.finish]-info.t[opts.start]).toLocaleString('tr-TR',{maximumFractionDigits:3})+' sn':
        opts.start!=null&&opts.finish!=null?' · Bitiş çıkıştan sonra olmalı.':''}</p>
    </div>}
  </div>
}

function events(r){
  if(r.test==='serbest')return [r.olay_kareleri.map((_,i)=>(i+1)+'. işaret'),r.olay_kareleri]
  if(r.salon)return [salonLabels(r.test,r.olay_kareleri.length),r.olay_kareleri]
  if(r.iki_kare)return [['Çıkış','Bitiş'],r.kareler]
  if(r.test==='505')return [['Giriş','Dönüş','Çıkış'],[r.giris_kare,r.donus_orta_kare,r.cikis_kare]]
  if(r.spider_mod==='yon')return [['Merkezden çıkış',...r.turlar.flatMap(k=>[k.yon,k.tur+'. merkeze dönüş'])],r.olay_kareleri]
  if(r.test==='spider')return [['Çıkış',...r.turlar.flatMap(k=>[k.tur+'. alış',k.tur+'. bırakma'])],
    [r.bas_kare,...r.turlar.flatMap(k=>[k.alis_kare,k.merkez_kare])]]
  if(r.test==='mekik')return [['Çıkış',...r.olay_kareleri.slice(2).map((_,i)=>(i+1)+'. dönüş'),'Bitiş'],r.olay_kareleri]
  return [['Çıkış','Orta','Bitiş'],r.kareler]
}

export function Correct({r,video,index,t,correct,busy}){
  const [labels,original]=events(r)
  const initial=original.map(Math.round)
  const [values,set]=useState(initial)
  const [selected,select]=useState(0)
  const [playing,play]=useState(false)
  useEffect(()=>{
    const v=video.current
    const sync=()=>play(!v.paused||v.seeking)
    sync()
    const events=['playing','pause','seeking','seeked','ended']
    events.forEach(name=>v.addEventListener(name,sync))
    return ()=>events.forEach(name=>v.removeEventListener(name,sync))
  },[video])
  const label=labels[selected]
  const replace=value=>values.map((v,i)=>i===selected?value:v)
  const changed=values.some((v,i)=>v!==initial[i])
  const direct=!changed&&!playing&&index!==values[selected]&&index>0
  const frames=direct?replace(index):values
  const inRange=v=>Number.isInteger(v)&&v>=0&&v<t.length
  const valid=frames.every((v,i)=>inRange(v)&&(!i||v>frames[i-1]))
  const low=selected?values[selected-1]+1:0
  const high=selected===values.length-1?t.length-1:values[selected+1]-1
  const canSave=valid&&(changed||direct)
  const assign=value=>{
    video.current.pause()
    set(replace(value))
  }
  return <details className="correct">
    <summary>Geçişleri düzelt</summary>
    <div className="marked">{labels.map((name,i)=><button key={i} type="button" className="link"
      aria-pressed={selected===i} disabled={busy||!inRange(values[i])} onClick={()=>{
        select(i)
        seek(video.current,t,values[i])
      }}>{name} · {values[i]}</button>)}</div>
    <p>Olayı seç ve kare numarasını yaz. Videoyu istediğin karede durdurup doğrudan da kaydedebilirsin.</p>
    <fieldset disabled={busy}>
      <div className="eventFields">
        <label>Olay
          <select aria-label="Düzeltilecek olay" value={selected} onChange={e=>{
            const i=+e.target.value
            select(i)
            if(inRange(values[i]))seek(video.current,t,values[i])
          }}>{labels.map((name,i)=><option key={i} value={i}>{name} · {values[i]} kare</option>)}</select>
        </label>
        <label>{label} karesi
          <input type="number" min={low} max={high} step="1" value={values[selected]}
            onChange={e=>assign(e.target.value===''?'':e.target.valueAsNumber)}
            onBlur={()=>{if(inRange(values[selected]))seek(video.current,t,values[selected])}}/>
        </label>
      </div>
      <div className="row">
        <button type="button" className="link" disabled={!inRange(values[selected])} onClick={()=>seek(video.current,t,values[selected])}>Olaya git</button>
        <button type="button" className="assign" disabled={playing||values[selected]===index}
          onClick={()=>assign(index)}>Kareyi ata · {index}</button>
      </div>
      <p aria-live="polite">{!valid?label+' için '+low+' ile '+high+' arasında bir tam kare seç. Kareler artan sırada olmalı.':
        changed?labels.map((name,i)=>values[i]!==initial[i]?name+' · '+initial[i]+' → '+values[i]:null).filter(Boolean).join(' / '):
        playing?'Kare seçmek için videoyu durdur.':direct?label+' · '+initial[selected]+' → '+index:
        'Kaydetmek için kare numarasını değiştir veya yeni bir kare ata.'}</p>
      {changed&&<button type="button" className="link" onClick={()=>{set(initial);seek(video.current,t,initial[selected])}}>Değişiklikleri geri al</button>}
      <button type="button" className="primary" disabled={busy||!canSave}
        onClick={()=>correct(frames)}>{busy?'Kaydediliyor…':direct?label+' · '+index+'. kareyi kullan ve kaydet':'Düzeltilmiş sonucu kaydet'}</button>
    </fieldset>
    <small>İlk sonuç geçmişte kalır. Yalnızca son sürüm gelişim grafiğine katılır. Elle ölçümde olaylar tam kareye yuvarlanır.</small>
  </details>
}
