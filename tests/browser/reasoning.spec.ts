import {test,expect} from '@playwright/test';

test('separate experimental pairs never replace the frozen comparison',async({page})=>{
  const report=await (await page.request.get('/data/research/running.json')).json();
  const evidence=['SG','JP'].map(market=>{
    const index=report.markets[market].items.findIndex((r:{basis:string})=>r.basis!=='multiple places');
    return {index,market,url:report.markets[market].items[index].url,fact:'A specific example'};
  });
  let stale=false;
  await page.route('**/data/reasoning/running.json',route=>route.fulfill({json:{
    version:1,topic:'running',latest:stale?'old':report.latest,
    findings:[{subject:'running club',question:'Which club would you join?',evidence}]
  }}));
  await page.goto('/research/#running');
  const region=page.getByRole('region',{name:'Reasoning experiment'});
  await expect(region.getByText('Which club would you join?')).toBeVisible();
  await expect(region.getByRole('link')).toHaveCount(2);
  await expect(page.getByRole('region',{name:'Evidence depth'})).toBeVisible();
  stale=true;
  await page.reload();
  await page.waitForLoadState('networkidle');
  await expect(region).toHaveCount(0);
  await expect(page.getByRole('region',{name:'Evidence depth'})).toBeVisible();
});
