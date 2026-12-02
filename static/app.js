// Dashboard frontend (sample project) — fetches the API and renders it.
async function load(path) {
  const res = await fetch(path);
  return res.json();
}

function card(label, value) {
  return `<div class="card"><b>${value}</b>${label}</div>`;
}

async function main() {
  const stats = await load('/api/stats');
  document.getElementById('cards').innerHTML =
    card('Conversations', stats.total_conversations) +
    card('Answers', stats.total_answers) +
    card('Escalated', stats.escalated) +
    card('Avg response (ms)', stats.avg_response_ms) +
    card('Avg rating', stats.avg_rating);

  const usage = await load('/api/usage');
  const max = Math.max(...usage.map(d => d.messages), 1);
  document.getElementById('usage').innerHTML = usage.map(d =>
    `<div>${d.day} — ${d.messages} messages
       <div class="bar" style="width:${Math.round(d.messages / max * 300)}px"></div>
     </div>`).join('');

  const convs = await load('/api/conversations');
  document.querySelector('#conversations tbody').innerHTML = convs.map(c =>
    `<tr><td>${c.title}</td><td>${c.user_name}</td><td>${c.message_count}</td>
         <td>${c.rating ?? '—'}</td><td>${c.escalated ? 'Yes' : 'No'}</td></tr>`).join('');
}

main().catch(err => { document.body.innerHTML += `<p>Error: ${err}</p>`; });
