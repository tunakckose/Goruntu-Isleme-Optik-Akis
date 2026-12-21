import {enter} from './login.mjs'
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true})
try{
  const p=await browser.newPage()
  p.setDefaultTimeout(15000)
  const errors=[]
  p.on('pageerror',e=>{console.error(e.message);errors.push(e.message)})
  p.on('dialog',d=>d.accept())
  await enter(p)
  await p.locator('.cards button').last().click()
  await p.locator('input[type=file][hidden]').setInputFiles('../Videolar/cmj 2.mp4')
  await p.locator('.markEvents button.primary').click()
  await p.locator('.preVideo video').evaluate(v=>{v.currentTime=1})
  await p.locator('.markEvents button.primary:not([disabled])').click()
  await p.getByLabel('İskelet göster').check()
  const [res]=await Promise.all([p.waitForResponse(r=>r.url().endsWith('/api/analiz/serbest'),{timeout:90000}),
    p.getByRole('button',{name:'Analizi başlat',exact:true}).click()])
  const data=await res.json()
  assert.equal(res.status(),201,JSON.stringify(data.detail))
  assert.ok(Math.abs(data.sonuc.toplam_s-1)<.1)
  await p.locator('.replay .correct').waitFor()
  const layer=await (await p.request.get(new URL(data.dosyalar['iz.json'],p.url()).href)).json()
  assert.ok(Object.keys(layer.eklemler).length>0)
  await p.locator('.replay video').evaluate((v,t)=>{v.currentTime=t},layer.t[Object.keys(layer.eklemler)[0]])
  await p.locator('.replay svg > line').first().waitFor({state:'attached'})
  await p.emulateMedia({media:'print'})
  assert.ok(await p.locator('.stats').isVisible())
  assert.ok((await p.pdf()).length>1000)
  await p.emulateMedia({media:'screen'})
  await p.getByText('Çöp kutusuna taşı').click()
  await p.getByText('Çöp kutusu',{exact:true}).click()
  await p.locator('.history').filter({hasText:'Serbest ölçüm'}).first().click()
  await p.getByText('Tüm sürümleri geri al').click()
  await p.getByText('Aktif kayıtlara dön').click()
  await p.locator('.history').filter({hasText:'Serbest ölçüm'}).first().waitFor()
  await p.getByText('Arşivi yedekle').click()
  await p.getByText(/Yedeklendi/).waitFor()
  assert.deepEqual(errors,[])
  console.log('Serbest ölçüm, iskelet, PDF, geri yükleme ve yedek doğrulandı.')
}finally{await browser.close()}
