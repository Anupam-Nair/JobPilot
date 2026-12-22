const corsHeaders = (origin) => ({
  "Access-Control-Allow-Origin": origin,
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type,X-JobPilot-Secret",
  "Access-Control-Max-Age": "86400",
  "Vary": "Origin",
});

function json(data, status, origin) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", ...corsHeaders(origin) },
  });
}

function equalSecret(a, b) {
  if (!a || !b || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function authorized(request, env) {
  const origin = request.headers.get("Origin") || "";
  const allowed = env.ALLOWED_ORIGIN || "";
  const supplied = request.headers.get("X-JobPilot-Secret") || "";
  return Boolean(allowed && origin === allowed && equalSecret(supplied, env.TRIGGER_SECRET || ""));
}

async function githubRequest(url, env, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      "Accept": "application/vnd.github+json",
      "Authorization": `Bearer ${env.GITHUB_TOKEN}`,
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "JobPilot-Private-Workflow-Relay",
      ...(options.headers || {}),
    },
  });
  return response;
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "null";
    if (request.method === "OPTIONS") {
      if (origin !== (env.ALLOWED_ORIGIN || "")) return new Response(null, { status: 403 });
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }

    const url = new URL(request.url);
    if (url.pathname === "/health" && request.method === "GET") {
      if (origin !== (env.ALLOWED_ORIGIN || "")) return json({ error: "Origin not allowed" }, 403, origin);
      return json({ ok: true, service: "JobPilot workflow relay" }, 200, origin);
    }

    if (!authorized(request, env)) return json({ error: "Not authorized. Check the dashboard origin and shared key." }, 403, origin);

    if (!env.GITHUB_TOKEN || !env.GITHUB_OWNER || !env.GITHUB_REPO) {
      return json({ error: "Worker is missing GitHub configuration." }, 500, origin);
    }

    if (url.pathname === "/trigger" && request.method === "POST") {
      const owner = encodeURIComponent(env.GITHUB_OWNER);
      const repo = encodeURIComponent(env.GITHUB_REPO);
      const workflow = encodeURIComponent(env.WORKFLOW_FILE || "discover.yml");
      const queuedAt = new Date().toISOString();
      const response = await githubRequest(
        `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/dispatches`,
        env,
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ref: env.DEFAULT_BRANCH || "main" }) },
      );
      if (!response.ok) {
        const detail = (await response.text()).slice(0, 700);
        return json({ error: `GitHub rejected the workflow dispatch (${response.status}). ${detail}` }, 502, origin);
      }
      return json({ ok: true, queued_at: queuedAt, message: "JobPilot discovery workflow queued on GitHub Actions." }, 202, origin);
    }

    if (url.pathname === "/status" && request.method === "GET") {
      const owner = encodeURIComponent(env.GITHUB_OWNER);
      const repo = encodeURIComponent(env.GITHUB_REPO);
      const workflow = encodeURIComponent(env.WORKFLOW_FILE || "discover.yml");
      const response = await githubRequest(
        `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/runs?per_page=1`, env,
      );
      if (!response.ok) return json({ error: `Could not read workflow status (${response.status}).` }, 502, origin);
      const data = await response.json();
      const run = data.workflow_runs?.[0];
      if (!run) return json({ status: "not_found", message: "No workflow runs found." }, 200, origin);
      return json({ status: run.status === "completed" ? (run.conclusion || "completed") : run.status, conclusion: run.conclusion, created_at: run.created_at, updated_at: run.updated_at, html_url: run.html_url, run_number: run.run_number }, 200, origin);
    }

    if (url.pathname === "/backup" && request.method === "POST") {
      if (!env.JOBPILOT_KV) return json({ error: "Cloud backup is not enabled. Add a KV namespace binding named JOBPILOT_KV." }, 503, origin);
      const length = Number(request.headers.get("Content-Length") || 0);
      if (length > 800000) return json({ error: "Backup is too large (limit 800 KB)." }, 413, origin);
      let body;
      try { body = await request.json(); } catch { return json({ error: "Invalid JSON body." }, 400, origin); }
      if (typeof body.blob !== "string" || body.blob.length > 800000) return json({ error: "Encrypted backup blob is missing or too large." }, 400, origin);
      await env.JOBPILOT_KV.put("jobpilot-private-encrypted-backup", body.blob, { metadata: { updated_at: new Date().toISOString() } });
      return json({ ok: true, saved_at: new Date().toISOString() }, 200, origin);
    }

    if (url.pathname === "/backup" && request.method === "GET") {
      if (!env.JOBPILOT_KV) return json({ error: "Cloud backup is not enabled. Add a KV namespace binding named JOBPILOT_KV." }, 503, origin);
      const blob = await env.JOBPILOT_KV.get("jobpilot-private-encrypted-backup");
      if (!blob) return json({ error: "No cloud backup found yet." }, 404, origin);
      return json({ blob }, 200, origin);
    }

    return json({ error: "Unknown endpoint." }, 404, origin);
  },
};
