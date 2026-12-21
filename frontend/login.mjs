import assert from 'node:assert/strict'

export async function enter(p){
  const base=process.env.TEMPO_URL
  const response=await p.request.post(base+'/api/giris',{data:{email:'browser@example.org',sifre:process.env.TEMPO_TEST_PASSWORD}})
  assert.equal(response.status(),200)
  await p.goto(base+'/')
  await p.locator('nav').getByText('Yeni analiz',{exact:true}).click()
}
