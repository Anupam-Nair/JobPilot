const assert = require('node:assert/strict');
const API = require('../site/company-intel.js');

assert.equal(API.normalizeCompany('Acme Technologies Pvt. Ltd.'), 'acme technologies');
const links = API.buildResearchLinks('Acme Technologies', 'Junior Mechanical Design Engineer');
assert.ok(links.some(x => x.label.includes('AmbitionBox employee reviews')));
assert.ok(links.some(x => decodeURIComponent(x.url).includes('site:ambitionbox.com')));
assert.ok(links.some(x => x.label.includes('interview')));
assert.equal(API.buildResearchLinks('', 'Role').length, 0);
assert.equal(API.sampleBand(5).label, 'Very small sample');
assert.equal(API.sampleBand(30).label, 'Limited sample');
assert.equal(API.sampleBand(100).label, 'Moderate sample');
assert.equal(API.sampleBand(300).label, 'Larger sample');
assert.equal(API.analyze({}).assessment, 'Insufficient information');
assert.ok(API.analyze({overall_rating:4.8,review_count:4}).flags.some(x => x.includes('very small')));
assert.equal(API.analyze({overall_rating:2.2,review_count:30}).assessment, 'Review carefully');
assert.equal(API.analyze({overall_rating:3.2,review_count:40}).assessment, 'Mixed / investigate');
assert.equal(API.analyze({overall_rating:4.1,review_count:300}).assessment, 'No major rating warning recorded');

const store = new Map();
const storage = { getItem:k=>store.has(k)?store.get(k):null, setItem:(k,v)=>store.set(k,v) };
const saved = API.save('Acme Technologies Pvt Ltd', {overall_rating:'3.7',review_count:'42',latest_review_date:'2026-08-01',concerns:'Some reviewers mention long shifts'}, storage);
assert.equal(saved.overall_rating, 3.7);
assert.equal(API.get('Acme Technologies', storage).review_count, 42);
assert.ok(API.summary('Acme Technologies', storage).includes('3.7/5'));
API.importData({ 'another company': {company:'Another Company'} }, storage);
assert.equal(API.getAll(storage)['another company'].company, 'Another Company');
assert.throws(() => API.save('', {}, storage), /company name/);
console.log('JobPilot v8 company-intel tests: 19 passed');
