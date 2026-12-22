/* JobPilot local match engine v7.2. No network calls; safe to run in the browser. */
(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.JobPilotMatcher = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const ROLE_GROUPS = {
    python_software: [
      'python developer', 'python engineer', 'python programmer', 'software developer',
      'software engineer', 'backend developer', 'backend engineer', 'automation developer',
      'scripting engineer', 'python automation'
    ],
    qa_testing: [
      'qa tester', 'qa engineer', 'quality assurance', 'software tester', 'test engineer',
      'software test', 'manual tester', 'automation tester', 'test automation', 'qa analyst',
      'ai tester', 'testing intern'
    ],
    mechanical_cad: [
      'mechanical engineer', 'mechanical design', 'design engineer', 'cad designer',
      'cad engineer', 'solidworks', 'autocad', 'product design engineer', 'product designer'
    ],
    cae_simulation: [
      'cae engineer', 'simulation engineer', 'ansys', 'fea engineer', 'finite element',
      'matlab engineer', 'thermal analyst', 'structural analyst', 'simulation analyst'
    ],
    robotics_embedded: [
      'robotics engineer', 'robotics software', 'robotics intern', 'ros developer',
      'ros engineer', 'embedded systems', 'embedded engineer', 'firmware engineer',
      'iot developer', 'arduino developer', 'control systems', 'automation engineer'
    ],
    data_quality_ai: [
      'data quality analyst', 'data analyst', 'ai evaluator', 'ai testing',
      'computer vision', 'image annotation', 'data annotation', 'model evaluation'
    ]
  };

  const ROLE_GROUP_LABELS = {
    python_software: 'Python / software development',
    qa_testing: 'Software QA / testing',
    mechanical_cad: 'Mechanical / CAD design',
    cae_simulation: 'CAE / simulation',
    robotics_embedded: 'Robotics / embedded / IoT',
    data_quality_ai: 'Data quality / AI evaluation'
  };

  const JUNIOR = /\b(entry[ -]?level|junior|graduate trainee|trainee|intern(ship)?|fresher|early career|no experience|0\s*(?:-|to)\s*2 years?|1\s*(?:-|to)\s*3 years?)\b/i;
  const EXCLUDED = /\b(translation|translator|transcription|transcriber|interpreter|linguist|localization|language evaluator|language annotator|speech annotation|audio annotation|sales representative|sales executive|sales engineer|business development|account executive|customer support|customer service|call ?cent(er|re)|telecaller|commission[ -]?only|unpaid internship|unpaid intern|volunteer)\b/i;

  function splitTerms(value) {
    return String(value || '').split(/[,;\n]+/).map(x => x.trim().toLowerCase()).filter(x => x.length > 1);
  }

  function escapeRegExp(value) {
    return String(value).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  function containsPhrase(haystack, phrase) {
    const phraseWords = String(phrase || '').trim().toLowerCase().split(/[\s\-_]+/).filter(Boolean);
    if (!phraseWords.length) return false;
    const pattern = phraseWords.map(escapeRegExp).join('[\\s\\-_]+');
    return new RegExp('(^|[^a-z0-9])' + pattern + '([^a-z0-9]|$)', 'i').test(String(haystack || '').toLowerCase());
  }

  function salaryMonthlyINR(raw) {
    let text = String(raw || '').toLowerCase().replace(/,/g, '').replace(/\brupees?\b/g, 'inr').trim();
    if (!text) return null;
    const isINR = /₹|\binr\b|\brs\.?\s|\blpa\b|\blakhs?\b/.test(text);
    if (!isINR) return null;

    const number = '(\\d+(?:\\.\\d+)?)';
    const lpaRange = new RegExp(number + '\\s*(?:[-–—]|to)\\s*' + number + '\\s*(?:lpa|lakhs?\\s*(?:per\\s*annum|p\\.?a\\.)?)', 'i').exec(text);
    const lpaSingle = new RegExp(number + '\\s*(?:lpa|lakhs?\\s*(?:per\\s*annum|p\\.?a\\.)?)', 'i').exec(text);
    if (lpaRange || lpaSingle) return Number((lpaRange || lpaSingle)[1]) * 100000 / 12;

    const unit = /(?:per\s*month|\/\s*month|monthly|\bpm\b)/i.test(text) ? 'month'
      : /(?:per\s*annum|per\s*year|\/\s*year|annually|yearly|p\.?a\.?)/i.test(text) ? 'year' : '';
    if (!unit) return null; // Never assume an unlabeled INR amount is monthly.

    const range = new RegExp('(?:₹|\\binr\\b|\\brs\\.?\\s*)?\\s*' + number + '\\s*(k|thousand)?\\s*(?:-|to)\\s*(?:₹|\\binr\\b|\\brs\\.?\\s*)?\\s*' + number + '\\s*(k|thousand)?', 'i').exec(text);
    const single = new RegExp('(?:₹|\\binr\\b|\\brs\\.?\\s*)\\s*' + number + '\\s*(k|thousand)?', 'i').exec(text);
    const match = range || single;
    if (!match) return null;
    const low = Number(match[1]) * (/k|thousand/i.test(match[2] || '') ? 1000 : 1);
    return unit === 'year' ? low / 12 : low;
  }

  function findExperienceRequirement(text) {
    const s = String(text || '').toLowerCase();
    let m = /\b(\d+)\s*(?:[-–—]|to)\s*(\d+)\s*\+?\s*years?\s+(?:of\s+)?experience\b/i.exec(s);
    if (m) return { min: Number(m[1]), max: Number(m[2]), text: m[0] };
    m = /\b(?:minimum|min\.?|at least)\s+(?:of\s+)?(\d+)\s*\+?\s*years?\b/i.exec(s)
      || /\b(\d+)\s*\+?\s*years?\s+(?:of\s+)?experience\b/i.exec(s)
      || /\bexperience\s+(?:of\s+)?(\d+)\s*\+?\s*years?\b/i.exec(s);
    if (m) return { min: Number(m[1]), max: Number(m[1]), text: m[0] };
    return null;
  }

  function degreeRequirement(text) {
    const s = String(text || '').toLowerCase();
    const preferred = /\b(degree|bachelor'?s?|b\.?tech|b\.?e\.?|graduation)\b.{0,70}\b(preferred|desirable|plus|nice to have|advantage)\b|\b(preferred|desirable|nice to have)\b.{0,70}\b(degree|bachelor'?s?|b\.?tech|b\.?e\.?)\b/i.test(s);
    const required = /\b(bachelor'?s? degree|degree|b\.?tech|b\.?e\.?|graduation)\b.{0,100}\b(required|mandatory|essential|must have)\b|\b(must have|requires|required|mandatory)\b.{0,80}\b(degree|bachelor|graduate|graduation|b\.?tech|b\.?e\.?)\b/i.test(s);
    if (preferred && !required) return 'preferred';
    if (required) return 'required';
    return 'not_stated';
  }

  function geoStatus(job) {
    const loc = [job.location, job.remote_scope].join(' ').toLowerCase();
    const desc = String(job.description || '').toLowerCase();
    const combined = loc + ' ' + desc;
    if (/(?:cannot|can't|unable to|do not|don't)\s+(?:hire|employ|accept|support).{0,60}\bindia\b|\bindia\b.{0,50}(?:not eligible|not supported|cannot apply|not available)/i.test(combined)) return 'no';
    if (/\b(us|usa|united states|uk|united kingdom|canada|europe|eu|australia|germany|france) only\b|must be (?:based|located|resident) in (?:the )?(?:us|usa|united states|uk|united kingdom|canada|europe)/i.test(combined)) return 'no';
    if (/\b(india|worldwide|anywhere|global|any country|asia pacific|apac)\b/i.test(loc)
      || /(?:work from|working from|eligible to work from|open to applicants in|accept applicants in).{0,40}\bindia\b/i.test(desc)
      || /\b(worldwide|anywhere|global|any country|asia pacific|apac)\b/i.test(desc)) return 'yes';
    return 'unknown';
  }

  function ageDays(job, now = Date.now()) {
    if (job.posted_age_days !== undefined && job.posted_age_days !== null && Number.isFinite(Number(job.posted_age_days))) return Math.max(0, Number(job.posted_age_days));
    if (!job.posted_at) return null;
    const timestamp = Date.parse(job.posted_at);
    return Number.isFinite(timestamp) ? Math.max(0, Math.floor((now - timestamp) / 86400000)) : null;
  }

  function scamSignals(job) {
    const text = [job.title, job.description, job.company, job.url].join(' ').toLowerCase();
    const flags = [];
    if (/pay (?:a )?fee|registration fee|training fee|security deposit|pay to apply|purchase.{0,20}kit/.test(text)) flags.push('Requests payment or deposit');
    if (/telegram\.me|whatsapp\.com|t\.me/.test(text)) flags.push('Off-platform messaging link; verify employer');
    if (/gmail\.com|yahoo\.com|outlook\.com/.test(text) && /recruit|hr|career/.test(text)) flags.push('Personal email domain; verify recruiter');
    if (/guaranteed job|earn daily|no interview/.test(text)) flags.push('Unusually strong hiring claim');
    return flags;
  }

  function activeRoleGroups(candidateRoles, candidateSkills) {
    const terms = [...candidateRoles, ...candidateSkills];
    return Object.entries(ROLE_GROUPS).filter(([, aliases]) => terms.some(term =>
      aliases.some(alias => term.includes(alias) || alias.includes(term) || containsPhrase(term, alias))
    ));
  }

  function personalized(job, profile, now = Date.now()) {
    const p = profile || {};
    const title = String(job.title || '').toLowerCase();
    const description = String(job.description || '').toLowerCase();
    const tags = Array.isArray(job.tags) ? job.tags.join(' ').toLowerCase() : '';
    const roleText = title + ' ' + tags;
    const searchable = roleText + ' ' + description;
    const roles = splitTerms(p.roles);
    const skills = splitTerms(p.skills);
    const groups = activeRoleGroups(roles, skills);
    const directTitleHits = roles.filter(term => containsPhrase(title, term)).slice(0, 8);
    const directDescriptionHits = roles.filter(term => !directTitleHits.includes(term) && containsPhrase(description, term)).slice(0, 8);
    const groupTitleHits = groups.filter(([, aliases]) => aliases.some(a => containsPhrase(title, a))).map(([key]) => key);
    const groupDescriptionHits = groups.filter(([, aliases]) => aliases.some(a => containsPhrase(description, a))).map(([key]) => key);
    const skillTitleHits = skills.filter(term => containsPhrase(roleText, term)).slice(0, 10);
    const skillDescriptionHits = skills.filter(term => !skillTitleHits.includes(term) && containsPhrase(description, term)).slice(0, 10);

    const breakdown = {
      role: Math.min(30, directTitleHits.length * 10 + groupTitleHits.length * 18 + directDescriptionHits.length * 3 + groupDescriptionHits.length * 2),
      skills: Math.min(25, skillTitleHits.length * 7 + skillDescriptionHits.length * 3),
      remote: 0, geography: 0, salary: 0, employment: 0, seniority: 0, freshness: 0
    };
    const reasons = [];
    const flags = [];
    const blockers = [];
    const unknowns = [];

    if (directTitleHits.length || groupTitleHits.length) {
      const labels = groupTitleHits.map(k => ROLE_GROUP_LABELS[k]);
      reasons.push('Target-role overlap in job title: ' + [...directTitleHits, ...labels].slice(0, 4).join(', '));
    } else if (directDescriptionHits.length || groupDescriptionHits.length) {
      reasons.push('Target-role terms found in job description, not title');
    } else {
      flags.push('No clear target-role match found');
    }
    if (skillTitleHits.length || skillDescriptionHits.length) {
      reasons.push('Profile skills found: ' + [...skillTitleHits, ...skillDescriptionHits].slice(0, 5).join(', '));
    } else {
      flags.push('No saved technical-skill terms found');
    }

    const remote = job.remote_status || 'unknown';
    if (remote === 'yes') { breakdown.remote = 10; reasons.push('Remote work is indicated by the listing source'); }
    else if (remote === 'no') blockers.push('Not fully remote');
    else { unknowns.push('Remote status not verified'); flags.push('Confirm the role is fully remote'); }

    const geo = geoStatus(job);
    if (geo === 'yes') { breakdown.geography = 10; reasons.push('India / worldwide / APAC eligibility appears possible'); }
    else if (geo === 'no') blockers.push('Listing appears restricted outside India');
    else { unknowns.push('India eligibility not confirmed'); flags.push('Confirm the employer accepts applicants working from India'); }

    const minPay = Number(p.pay || 20000);
    const monthly = salaryMonthlyINR(job.salary_text);
    if (monthly !== null) {
      if (monthly < minPay) blockers.push('Disclosed INR salary is below the monthly minimum');
      else { breakdown.salary = 10; reasons.push('Disclosed INR salary meets the monthly floor (lower bound)'); }
    } else { unknowns.push('Salary not disclosed or pay period unclear'); flags.push('Verify salary and payment period'); }

    const emp = String(job.employment_type || '').toLowerCase() + ' ' + title;
    if (/unpaid|without pay|volunteer|commission[ -]?only/.test(searchable)) blockers.push('Unpaid / volunteer / commission-only role');
    else if (/part[ -]?time|freelance|temporary|contractor/.test(emp)) blockers.push('Employment type is outside full-time / paid internship preference');
    else if (/full[ -]?time|intern(ship)?|trainee/.test(emp)) { breakdown.employment = 5; reasons.push('Full-time / internship / trainee wording found'); }
    else { unknowns.push('Employment type unclear'); flags.push('Confirm full-time or paid-internship status'); }

    if (EXCLUDED.test(title)) blockers.push('Job title matches an excluded job category');
    const exp = findExperienceRequirement(searchable);
    const maxExperience = Number(p.maxExperience || 3);
    if (exp && exp.max > maxExperience) blockers.push(`Experience requirement appears to exceed ${maxExperience} years (${exp.text})`);
    else if (JUNIOR.test(title + ' ' + description.slice(0, 2500)) || (exp && exp.max <= maxExperience)) {
      breakdown.seniority = 5;
      reasons.push('Entry-level / junior / experience-compatible signal found');
    } else { unknowns.push('Seniority or experience requirement unclear'); flags.push('Verify required experience level'); }

    const degree = degreeRequirement(description);
    const education = String(p.education || '').toLowerCase();
    const degreeNotAwarded = /not awarded|backlog|arrear|not graduated|not yet graduated|degree pending/.test(education);
    if (degree === 'required' && degreeNotAwarded) blockers.push('Mandatory awarded degree appears incompatible with the saved education status');
    else if (degree === 'required') { unknowns.push('Mandatory degree requirement needs personal verification'); flags.push('Degree appears mandatory; verify eligibility'); }
    else if (degree === 'preferred') flags.push('Degree is preferred, not clearly mandatory');

    const age = ageDays(job, now);
    if (age !== null) {
      if (age <= 3) breakdown.freshness = 5;
      else if (age <= 7) breakdown.freshness = 4;
      else if (age <= 30) breakdown.freshness = 2;
      else if (age > 45) flags.push(`Listing is ${Math.floor(age)} days old; verify it is still open`);
    } else { unknowns.push('Posting date unavailable'); flags.push('Posting date could not be verified'); }

    const scam = scamSignals(job);
    flags.push(...scam);
    if (scam.some(x => x === 'Requests payment or deposit' || x === 'Unusually strong hiring claim')) blockers.push('Potentially unsafe recruitment signal; do not pay or share sensitive details');

    const score = Math.max(0, Math.min(100, Object.values(breakdown).reduce((sum, n) => sum + n, 0)));
    const relevance = breakdown.role + breakdown.skills;
    let status = 'low_fit';
    if (blockers.length) status = 'no_go';
    else if (score >= 72 && relevance >= 16 && unknowns.length <= 1) status = 'strong_match';
    else if (score >= 32 || unknowns.length) status = 'review';

    const confidence = unknowns.length <= 1 ? 'High evidence' : unknowns.length <= 3 ? 'Partial evidence' : 'Low evidence';
    return {
      ...job,
      personal_score: score,
      personal_eligibility: status,
      personal_confidence: confidence,
      personal_reasons: reasons,
      personal_flags: [...new Set(flags)],
      personal_exclusions: [...new Set(blockers)],
      scam_flags: scam,
      personal_salary_monthly_inr: monthly,
      personal_age_days: age,
      personal_breakdown: breakdown,
      personal_role_groups: [...new Set([...groupTitleHits, ...groupDescriptionHits])].map(k => ROLE_GROUP_LABELS[k]),
      personal_experience_requirement: exp,
      personal_degree_signal: degree,
      personal_geo_status: geo
    };
  }

  return { splitTerms, containsPhrase, salaryMonthlyINR, findExperienceRequirement, degreeRequirement, geoStatus, personalized, ROLE_GROUPS };
});
