export function needsFastRefresh(matches, now = Date.now()) {
 return matches.some(match => {
  if (match.status === 'live' || match.status === 'halftime') return true;
  if (match.status !== 'scheduled') return false;
  const untilKickoff = Date.parse(match.kickoff_at) - now;
  return untilKickoff >= -15 * 60000 && untilKickoff <= 5 * 60000;
 });
}

export function nextPublicRefresh(failures, retryAfter, random = Math.random, {quiet = false, resume = false} = {}) {
 if (!failures) {
  if (resume) return 1000 + Math.floor(random() * 4001);
  return quiet ? 50000 + Math.floor(random() * 20001) : 20000 + Math.floor(random() * 10001);
 }
 const backoff = Math.min(120000, 15000 * 2 ** Math.min(failures - 1, 3));
 return Math.max(retryAfter || 0, backoff + Math.floor(random() * 15001));
}

export function snapshotTime(headers, now = Date.now()) {
 const age = headers.get('X-Trofeu-Snapshot-Age');
 return now - (/^\d+$/.test(age ?? '') ? Number(age) * 1000 : 0);
}
