import {enter} from './login.mjs'
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true})
try{
  const p=await browser.newPage({viewport:{width:375,height:880}})
  p.setDefaultTimeout(20000)
  const errors=[]
  p.on('pageerror',e=>{console.error(e.message);errors.push(e.message)})
  await enter(p)
  const tests=[['cmj',3,0],['lateral',8,29.24],['kombine',2,15],['shuttle',3,20]]
  for(const [i,[test,count,total]] of tests.entries()){
    await p.locator('.cards button').nth(i+4).click()
    await p.locator('.sample').first().click()
    await p.locator('.preVideo .steps').waitFor()
    async function save(button){
      const [res]=await Promise.all([p.waitForResponse(r=>r.url().endsWith('/api/analiz/'+test),{timeout:90000}),button.click()])
      const data=await res.json()
      assert.equal(res.status(),201,JSON.stringify(data.detail))
      await p.locator('.directions table').waitFor()
      assert.equal(await p.locator('.directions tbody tr').count(),count)
      assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      return data
    }
    const a=await save(p.getByRole('button',{name:'Analizi başlat',exact:true}))
    if(test==='cmj')assert.ok(a.sonuc.en_iyi_cm>15&&a.sonuc.en_iyi_cm<35)
    else assert.equal(a.sonuc.mesafe_m,total)
    await p.locator('.correct summary').click()
    await p.locator('.correct input').fill(String(a.sonuc.olay_kareleri[0]+1))
    const b=await save(p.getByText('Düzeltilmiş sonucu kaydet'))
    assert.equal(b.onceki,a.id)
    assert.equal(b.sonuc.olay_kareleri[0],a.sonuc.olay_kareleri[0]+1)
    await p.getByText('Geri dön').click()
    console.log(test,a.sonuc.en_iyi_cm||a.sonuc.toplam_s)
  }
  await p.locator('.cards button').nth(4).click()
  await p.locator('.sample').filter({hasText:'cmj 2.mp4'}).click()
  await p.locator('.preVideo .steps').waitFor()
  const [jump]=await Promise.all([p.waitForResponse(r=>r.url().endsWith('/api/analiz/cmj'),{timeout:90000}),
    p.getByRole('button',{name:'Analizi başlat',exact:true}).click()])
  const data=await jump.json()
  assert.equal(jump.status(),201,JSON.stringify(data.detail))
  assert.equal(data.sonuc.sicramalar.length,1)
  const [takeoff,landing]=data.sonuc.olay_kareleri
  assert.ok(Math.abs(takeoff-40)<=1&&Math.abs(landing-56)<=1)
  await p.locator('.directions table').waitFor()
  console.log('CMJ önden',takeoff,landing,data.sonuc.en_iyi_cm)
  assert.deepEqual(errors,[])
} finally{await browser.close()}
