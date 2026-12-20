export function nextPublicRefresh(failures, retryAfter, random = Math.random) {
 const healthyDelay = 20000 + Math.floor(random() * 10001);
 if (!failures) return healthyDelay;
 const backoff = Math.min(120000, 15000 * 2 ** Math.min(failures - 1, 3));
 return Math.max(retryAfter || 0, backoff + Math.floor(random() * 15001));
}

export function snapshotTime(headers, now = Date.now()) {
 const age = headers.get('X-Trofeu-Snapshot-Age');
 return now - (/^\d+$/.test(age ?? '') ? Number(age) * 1000 : 0);
}
