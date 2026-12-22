import { test, expect } from '@playwright/test';

test('standalone research links restore topics without loading the recording',async({page})=>{
  const recordings:string[]=[];
  page.on('request',r=>{if(r.url().includes('/data/manifest.json'))recordings.push(r.url());});
  await page.goto('/research/#travel');
  await expect(page.getByRole('heading',{name:'Capsule hotels & glamping'})).toBeVisible();
  await page.getByRole('button',{name:'Microdramas',exact:true}).click();
  await expect(page).toHaveURL(/#microdramas$/);
  await expect(page.getByText('What turns up across markets?')).toBeVisible();
  expect(recordings).toEqual([]);
});

test('compare saved Monid findings offline and trace a theme to original evidence', async ({page})=>{
  await page.setViewportSize({width:390,height:844});
  const api:string[]=[];
  page.on('request',req=>{if(req.url().includes('/api/')) api.push(req.url());});
  await page.goto('/explore/');
  const panel=page.getByRole('region',{name:'Market research'});
  for(const name of ['Matcha','Microdramas','Capsule hotels & glamping']){
    await panel.getByRole('button',{name,exact:true}).click();
    await expect(panel.getByText('What turns up across markets?')).toBeVisible();
    await expect(panel.locator('.scan-world button')).toHaveCount(5);
    const results=panel.locator('[aria-label="Filtered evidence"]');
    await expect(results.locator('a').first()).toHaveAttribute('href',/^https?:/);
    await panel.getByLabel('Sampled threads').check();
    await expect(results.locator('article').first()).toBeVisible();
    await panel.getByRole('button',{name:'Reset research filters'}).click();
    await panel.getByRole('button',{name:/Singapore/}).click();
    await panel.getByLabel('Research source').selectOption('web');
    await expect(results.locator('article').first()).toContainText('SG · web');
    await panel.getByText('Search coverage and English controls').click();
    await expect(panel.getByText(/distinct URLs/).first()).toBeVisible();
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  }
  expect(api).toEqual([]);
});

test('compare the reviewed cases with the original questions and automatic matches',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  for (const topic of ['matcha','microdramas','travel']) {
    await page.goto('/research/#'+topic);
    const section=page.getByRole('region',{name:'Semantic comparison'});
    await expect(section.getByRole('article')).toHaveCount(2);
    await expect(section.getByText(/Keyword question/).first()).toBeVisible();
    await section.getByText(/Check evidence/).first().click();
    await expect(section.getByText('Original ↗').first()).toHaveAttribute('href',/^https?:/);
    await expect(section.getByText(/Next test/).first()).toBeVisible();
    await section.getByText(/Automatic semantic matches/).first().click();
    await expect(section.getByText(/Up to four closest/).first()).toBeVisible();
    await section.getByText(/What did Pulse group/).click();
    await expect(section.getByText(/three similarity settings/)).toBeVisible();
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  }
});

test('a stale semantic review cannot replace or contaminate a refreshed report',async({page})=>{
  await page.route('**/data/semantic/matcha.json',async route=>{
    const response=await route.fetch();
    await route.fulfill({json:{...await response.json(),latest:'stale'}});
  });
  await page.goto('/research/#matcha');
  await page.waitForLoadState('networkidle');
  await expect(page.getByText('What turns up across markets?')).toBeVisible();
  await expect(page.getByRole('region',{name:'Semantic comparison'})).toHaveCount(0);
});

test('automatic leads work without the reviewed examples and expose their sources',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.route('**/data/semantic/**',r=>r.fulfill({status:404}));
  for(const topic of ['travel','matcha','microdramas']){
    await page.goto('/research/#'+topic);
    const region=page.getByRole('region',{name:'Automatic insights'});
    await expect(region.getByRole('article')).toHaveCount(topic==='travel'?2:1);
    await expect(region.getByText(/Depends on a single link/).first()).toBeVisible();
    if(topic==='travel')await expect(region.getByText(/Counterexample/)).toBeVisible();
    await region.getByText(/Check automatic evidence/).first().click();
    await expect(region.locator('ol a').first()).toHaveAttribute('href',/^https:/);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  }
});

test('an incorrect automatic source reference hides the affected report',async({page})=>{
  await page.route('**/data/insights/matcha.json',async route=>{
    const data=await (await route.fetch()).json();
    data.findings[0].sides[0].refs[0].index=99999;
    await route.fulfill({json:data});
  });
  await page.goto('/research/#matcha');
  await page.waitForLoadState('networkidle');
  await expect(page.getByRole('region',{name:'Automatic insights'})).toHaveCount(0);
  await expect(page.getByText('What turns up across markets?')).toBeVisible();
});
