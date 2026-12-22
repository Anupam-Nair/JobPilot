const assert = require('node:assert/strict');
const matcher = require('../site/matcher.js');

function run(name, fn) {
  try { fn(); console.log(`✓ ${name}`); }
  catch (error) { console.error(`✗ ${name}`); throw error; }
}

run('salary range in LPA uses lower bound', () => {
  assert.equal(matcher.salaryMonthlyINR('₹3-5 LPA'), 25000);
});

run('annual INR range uses lower bound and converts to monthly', () => {
  assert.equal(matcher.salaryMonthlyINR('INR 300000 - 500000 per annum'), 25000);
});

run('monthly INR range uses lower bound', () => {
  assert.equal(matcher.salaryMonthlyINR('₹20,000 - ₹25,000 per month'), 20000);
});

run('unknown salary period is not assumed to be monthly', () => {
  assert.equal(matcher.salaryMonthlyINR('₹20,000'), null);
});

run('non-INR salary is not treated as INR', () => {
  assert.equal(matcher.salaryMonthlyINR('USD 4,000 per month'), null);
});

run('experience ranges return their upper bound', () => {
  assert.deepEqual(matcher.findExperienceRequirement('Requires 1-3 years of experience'), {
    min: 1, max: 3, text: '1-3 years of experience'
  });
});

run('en-dash experience range is detected', () => {
  const result = matcher.findExperienceRequirement('Requires 1–3 years of experience');
  assert.equal(result.max, 3);
});

run('single-year experience requirement is detected', () => {
  const result = matcher.findExperienceRequirement('Requires 4 years of experience');
  assert.equal(result.max, 4);
});

run('degree preferred is not classified as mandatory', () => {
  assert.equal(matcher.degreeRequirement("Bachelor's degree preferred"), 'preferred');
});

run('mandatory degree is detected', () => {
  assert.equal(matcher.degreeRequirement("Bachelor's degree required"), 'required');
});

run('India-excluding role is detected', () => {
  assert.equal(matcher.geoStatus({location:'Remote - US only', description:'Applicants must be based in the US.'}), 'no');
});

run('Python software role aliases match title', () => {
  const result = matcher.personalized({
    id:'t1', title:'Junior Python Software Engineer', company:'Example',
    location:'Remote - India', remote_status:'yes', remote_scope:'India',
    salary_text:'₹3-5 LPA', employment_type:'Full-time', posted_at:new Date().toISOString(),
    description:'Entry-level Python role. Requires Python, MySQL and 1-2 years of experience.', tags:['Python']
  }, {
    roles:'Junior Python Developer, Software QA Tester',
    skills:'Python, MySQL, MATLAB, SolidWorks', pay:20000,
    education:'B.Tech coursework completed; active backlogs remain; degree not awarded'
  });
  assert.ok(result.personal_score >= 72, `score was ${result.personal_score}`);
  assert.equal(result.personal_eligibility, 'strong_match');
  assert.ok(result.personal_role_groups.includes('Python / software development'));
  assert.equal(Object.values(result.personal_breakdown).reduce((a,b)=>a+b,0), result.personal_score);
  assert.ok(result.personal_score <= 100);
});

run('mandatory degree blocks candidate with unawarded degree', () => {
  const result = matcher.personalized({
    id:'t2', title:'Junior Mechanical Engineer', company:'Example',
    location:'Remote - India', remote_status:'yes', remote_scope:'India',
    salary_text:'₹25,000 per month', employment_type:'Full-time', posted_at:new Date().toISOString(),
    description:"Bachelor's degree required. Entry-level role. SolidWorks experience."
  }, {
    roles:'Junior Mechanical Design Engineer', skills:'SolidWorks, AutoCAD', pay:20000,
    education:'Active backlogs remain; degree not awarded'
  });
  assert.equal(result.personal_eligibility, 'no_go');
  assert.ok(result.personal_exclusions.some(x=>/degree/i.test(x)));
});

run('unknown remote, location and salary are review items, not hard rejection', () => {
  const result = matcher.personalized({
    id:'t3', title:'Junior QA Tester', company:'Example', location:'Not stated',
    remote_status:'unknown', salary_text:'', employment_type:'Full-time',
    description:'Junior tester. Manual testing and Python experience.'
  }, {roles:'Software QA Tester',skills:'Python',pay:20000,education:'Degree not awarded'});
  assert.equal(result.personal_eligibility, 'review');
  assert.equal(result.personal_exclusions.length, 0);
});

console.log('All JobPilot matcher checks passed.');
