import {enter} from './login.mjs'
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true})
const base=process.env.TEMPO_URL
try{
  const p=await browser.newPage({viewport:{width:375,height:900}})
  p.setDefaultTimeout(15000)
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  await enter(p)
  const ad='Yön denemesi '+Date.now()
  const athlete=await p.request.post(base+'/api/sporcular',{data:{ad}})
  const {id}=await athlete.json()
  try{
    await p.reload()
    await p.locator('nav').getByText('Yeni analiz',{exact:true}).click()
    await p.locator('.cards button').nth(3).click()
    await p.locator('.drop input').setInputFiles('../Videolar/spider-drill.mp4')
    await p.getByText(/Yön koşusu · Sporcunun/).waitFor()
    await p.locator('.settings select').first().selectOption(id)
    await p.getByLabel('Beş tek yön mesafesi',{exact:false}).fill('4 5 6 7 8')
    await p.locator('.markEvents summary').click()
    await p.getByText(/İlk çıkış görünmüyor/).click()
    await p.waitForFunction(()=>document.querySelector('.preVideo video')?.readyState>=2)
    for(const i of [45,99,151,196,241,294,351,388,422]){
      await p.locator('.preVideo video').evaluate((v,i)=>{v.currentTime=(i+.25)/29.97},i)
      await p.getByText('· '+i+'. kareyi ekle',{exact:false}).click()
    }
    async function save(label){
      const [res]=await Promise.all([p.waitForResponse(r=>r.url().endsWith('/api/analiz/spider'),{timeout:60000}),p.getByText(label,{exact:true}).click()])
      const data=await res.json()
      assert.equal(res.status(),201,JSON.stringify(data.detail))
      assert.equal(data.sonuc.nominal_mesafe_m,52)
      assert.equal(data.sonuc.turlar[0].tek_yon_m,5)
      await p.locator('.directions table').waitFor()
      assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    }
    await save('Analizi başlat')
    await p.locator('.correct summary').click()
    await p.locator('.correct input').fill('46')
    await save('Düzeltilmiş sonucu kaydet')
    await p.getByText('Geri dön').click()
    await save('Analizi başlat')
    await p.locator('nav').getByText('Geçmiş').click()
    await p.locator('main>label select').selectOption(id)
    await p.getByText('Yönlere göre süre farkı').waitFor()
    assert.equal(await p.locator('.progress .directions tbody tr').count(),4)
    assert.match(await p.locator('.records').innerText(),/2 ölçüm/)
    assert.equal(await p.locator('.history').count(),3)
    await p.locator('.filters input').fill('spider-drill')
    const [download]=await Promise.all([p.waitForEvent('download'),p.getByText('Güncel ölçümleri indir (CSV)').click()])
    const stream=await download.createReadStream()
    let csv=''
    for await(const part of stream)csv+=part.toString()
    assert.equal(csv.split('\r\n').length,3)
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    assert.deepEqual(errors,[])
    console.log('Yön karşılaştırması, dokuz olay, mesafe ve sürüm süzme geçti.')
  }finally{await p.request.delete(base+'/api/sporcular/'+id)}
}finally{await browser.close()}