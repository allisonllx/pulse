import {test, expect} from '@playwright/test';

test('phase 2 shows the nested samples without calling any collection endpoint', async ({page})=>{
  const requests:string[]=[];
  page.on('request',r=>{if(r.url().includes('/api/'))requests.push(r.url());});
  await page.setViewportSize({width:390,height:844});
  for(const topic of ['running','blindboxes','coworking']){
    await page.goto('/research/#'+topic);
    const region=page.getByRole('region',{name:'Evidence depth'});
    await expect(region.getByText('Original depth')).toBeVisible();
    await expect(region.getByText('Extended sample',{exact:true})).toBeVisible();
    await region.getByText(/Inspect semantic groups/).click();
    await expect(region.getByText(/These examples share/)).toBeVisible();
    await expect(page.getByText('Browse the collected evidence')).toBeVisible();
    await expect(page.getByRole('region',{name:'Semantic comparison'})).toHaveCount(0);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  }
  expect(requests).toEqual([]);
});
