import {enter} from './login.mjs'
import {chromium} from 'playwright-core'
import {mkdir} from 'node:fs/promises'
import assert from 'node:assert/strict'

await mkdir('.kontrol',{recursive:true})
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true})
try{
  const p=await browser.newPage({viewport:{width:1280,height:960}})
  p.setDefaultTimeout(5000)
  const profiles=[{id:'a',ad:'Ada Kaya'},{id:'b',ad:'Can Deniz'}]
  const rows=[
    ['a','sprint',10,5],['a','sprint',10,4],['a','sprint',10,4.5],
    ['b','sprint',10,2],['a','sprint',20,7],['a','505',10,6],
    ['a','mekik',20,9,'5-10-5'],['a','mekik',20,10,'uyarlama'],
    ['a','spider',null,12],['a','spider',null,12]
  ].map(([sporcu_id,test,mesafe_m,sure,rota],i)=>({
    sporcu_id,test,mesafe_m,sure,rota,id:String(i),video:'test-'+i+'.mp4',
    tarih:Date.UTC(2026,10,i+1),ad:profiles.find(s=>s.id===sporcu_id).ad
  })).reverse()
  await p.route('**/api/sporcular',r=>r.fulfill({json:profiles}))
  await p.route('**/api/gecmis',r=>r.fulfill({json:rows}))
  await enter(p)
  await p.locator('nav').getByText('Geçmiş').click()
  const athlete=p.locator('main>label select')
  await athlete.selectOption('a')
  const course=p.getByLabel('Karşılaştırılacak parkur')
  await course.waitFor()
  assert.equal(await course.locator('option').count(),6)
  assert.equal(await p.locator('.difference').innerText(),'Süre değişmedi')
  await course.selectOption({label:'Sprint · 10 m (3)'})
  const diff=p.locator('.difference')
  assert.equal(await diff.innerText(),'Süre 0,50 sn uzadı (%12,5)')
  await p.locator('.plot button').first().click()
  assert.equal(await diff.innerText(),'Süre 0,50 sn kısaldı (%10)')
  await p.locator('.compare select').last().selectOption('1')
  assert.equal(await diff.innerText(),'Süre 1,00 sn kısaldı (%20)')
  for(const width of [1280,360]){
    await p.setViewportSize({width,height:950})
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await p.screenshot({path:'.kontrol/gelisim'+width+'.png',fullPage:true})
  }
  await athlete.selectOption('b')
  await p.getByText(/bir ölçüm daha ekle/).waitFor()
  assert.equal(await diff.count(),0)
  console.log('Gelişim grafiği ve karşılaştırmalar geçti.')
}finally{await browser.close()}
