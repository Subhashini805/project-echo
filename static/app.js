let state = null;

async function api(url, options={}) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}

function toast(message) {
  const el = document.getElementById('toast');
  el.textContent = message; el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 2200);
}

async function load() {
  state = await api('/api/state');
  render();
}

function esc(value='') {
  const d = document.createElement('div'); d.textContent = value; return d.innerHTML;
}

function navigate(page) {
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === page));
  document.querySelectorAll('.nav').forEach(n => n.classList.toggle('active', n.dataset.page === page));
  const titles = {overview:'Digital Twin Overview',profile:'Profile',skills:'My Skills',projects:'Projects',documents:'Documents',chat:'AI Chat Assistant',evidence:'Evidence Sources',settings:'Settings'};
  document.getElementById('page-title').textContent = titles[page] || page;
  window.scrollTo(0,0);
}

function render() {
  const p = state.profile;
  document.getElementById('hero-name').textContent = p.name;
  document.getElementById('hero-headline').textContent = p.headline;
  document.getElementById('chat-name').textContent = p.name;
  document.getElementById('skill-count').textContent = state.skills.length;
  document.getElementById('project-count').textContent = state.projects.length;
  document.getElementById('document-count').textContent = state.documents.length;
  const form = document.getElementById('profile-form');
  ['name','headline','bio','education','career_goals'].forEach(k => form.elements[k].value = p[k] || '');
  document.getElementById('overview-projects').innerHTML = state.projects.slice(0,3).map(x =>
    `<div class="project-row"><div><b>${esc(x.name)}</b><br><small>${esc(x.technologies)}</small></div><span>↗</span></div>`).join('');
  document.getElementById('skills-grid').innerHTML = state.skills.map(s =>
    `<article class="card"><h3>${esc(s.name)}</h3><p>${esc(s.level)} proficiency</p><div class="card-actions"><button onclick="editItem('skills',${s.id})">Edit</button><button class="delete" onclick="deleteItem('skills',${s.id})">Delete</button></div></article>`).join('');
  document.getElementById('projects-grid').innerHTML = state.projects.map(x =>
    `<article class="card"><h3>${esc(x.name)}</h3><p>${esc(x.description)}</p><div class="chips"><span class="chip">${esc(x.technologies)}</span></div><p><small>Outcome:</small> ${esc(x.outcome)}</p><div class="card-actions"><button onclick="editItem('projects',${x.id})">Edit</button><button class="delete" onclick="deleteItem('projects',${x.id})">Delete</button></div></article>`).join('');
  document.getElementById('documents-list').innerHTML = state.documents.map(d =>
    `<div class="document-row"><div><b>${esc(d.filename)}</b><br><small>${d.file_type.toUpperCase()} · ${d.approved ? 'Approved' : 'Hidden'} · ${d.uploaded_at || ''}</small></div><div><button class="ghost" onclick="toggleDoc(${d.id},${d.approved ? 0 : 1})">${d.approved ? 'Hide' : 'Approve'}</button> <button class="danger-btn" onclick="deleteDoc(${d.id})">Delete</button></div></div>`).join('') || '<p style="color:#8494aa">No documents uploaded yet.</p>';
  document.getElementById('consent').checked = !!state.settings.consent;
  document.getElementById('demo-mode').checked = !!state.settings.demo_mode;
  renderEvidence();
}

function renderEvidence(items) {
  const container = document.getElementById('chat-evidence');
  const count = document.getElementById('evidence-count');
  if (items) {
    count.textContent = `${items.length} source${items.length === 1 ? '' : 's'}`;
    container.innerHTML = items.map(e => `<div class="evidence-card"><b>${esc(e.source)}</b><p>${esc(e.text)}</p></div>`).join('') || 'No supporting source was found.';
  }
  const all = [];
  state.skills.forEach(s => all.push({source:`Profile · Skill: ${s.name}`,text:`${s.name} — ${s.level}`,kind:'Profile'}));
  state.projects.forEach(x => all.push({source:`Profile · Project: ${x.name}`,text:`${x.description} Technologies: ${x.technologies}. Outcome: ${x.outcome}`,kind:'Profile'}));
  state.achievements.forEach(a => all.push({source:`Profile · Achievement: ${a.title}`,text:a.description,kind:'Profile'}));
  state.documents.forEach(d => all.push({source:d.filename,text:`Approved document: ${d.filename}`,kind:'Document'}));
  document.getElementById('evidence-all').innerHTML = all.map(e =>
    `<div class="evidence-card"><b>${esc(e.source)}</b><p>${esc(e.text)}</p><small>${e.kind}</small></div>`).join('');
}

document.querySelectorAll('.nav').forEach(b => b.addEventListener('click',()=>navigate(b.dataset.page)));
document.querySelectorAll('[data-go]').forEach(b => b.addEventListener('click',()=>navigate(b.dataset.go)));
document.getElementByById('demo-btn').addEventListener('click',()=>navigate('chat'));

document.getElementById('save-profile').addEventListener('click', async ()=>{
  const f=document.getElementById('profile-form');
  await api('/api/profile',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(f).entries()))});
  await load(); toast('Profile approved and saved');
});

function openDialog(kind,id) {
  const configs={
    skills:{title:'Skill',fields:[['name','Name'],['level','Level']]},
    projects:{title:'Project',fields:[['name','Name'],['description','Description'],['technologies','Technologies'],['outcome','Outcome']]},
    achievements:{title:'Achievement',fields:[['title','Title'],['description','Description']]}
  };
  const item=id ? state[kind].find(x=>x.id===id) : null;
  const cfg=configs[kind];
  document.getElementById('dialog-title').textContent=(item?'Edit ':'Add ')+cfg.title;
  document.getElementById('dialog-fields').innerHTML=cfg.fields.map(([key,label])=>`<label>${label}<textarea name="${key}" rows="${key==='description'||key==='outcome'?3:1}" required>${esc(item?item[key]:'')}</textarea></label>`).join('');
  document.getElementById('item-form').dataset.kind=kind; document.getElementById('item-form').dataset.id=id||'';
  document.getElementById('item-dialog').showModal();
}
window.editItem=(kind,id)=>openDialog(kind,id);
document.getElementById('add-skill').onclick=()=>openDialog('skills');
document.getElementById('add-project').onclick=()=>openDialog('projects');
document.getElementById('item-form').addEventListener('submit',async e=>{
  e.preventPreventDefault?.();
});
// Dialog submit handler (the browser's method=dialog otherwise closes before fetch)
document.getElementById('dialog-save').addEventListener('click',async e=>{
  e.preventDefault();
  const form=document.getElementById('item-form'), kind=form.dataset.kind, id=form.dataset.id;
  const data=Object.fromEntries(new FormData(form).entries());
  await api(`/api/${kind}${id?'/'+id:''}`,{method:id?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  document.getElementById('item-dialog').close(); await load(); toast(`${kind.slice(0,-1)} saved`);
});

window.deleteItem=async(kind,id)=>{if(confirm('Delete this approved item?')){await api(`/api/${kind}/${id}`,{method:'DELETE'});await load();toast('Item deleted')}};

document.getElementById('file-input').addEventListener('change',async e=>{
  const file=e.target.files[0]; if(!file)return;
  const fd=new FormData();fd.append('file',file);
  try{await api('/api/documents',{method:'POST',body:fd});await load();toast('Document processed and approved')}catch(err){toast(err.message)}
  e.target.value='';
});

window.deleteDoc=async id=>{if(confirm('Delete this document?')){await api(`/api/documents/${id}`,{method:'DELETE'});await load();toast('Document deleted')}};
window.toggleDoc=async(id,approved)=>{await api(`/api/documents/${id}/approval`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({approved})});await load();toast(approved?'Document approved':'Document hidden')};

async function sendQuestion(question) {
  if(!question)return;
  const messages=document.getElementById('messages');
  messages.insertAdjacentHTML('beforeend',`<div class="message user">${esc(question)}</div>`);
  const result=await api('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})});
  messages.insertAdjacentHTML('beforeend',`<div class="message assistant">${esc(result.answer)}</div>`);
  document.getElementById('chat-question').value='';
  renderEvidence(result.evidence); messages.scrollTop=messages.scrollHeight;
}
document.getElementById('chat-form').addEventListener('submit',e=>{e.preventDefault();sendQuestion(document.getElementById('chat-question').value.trim())});
document.querySelectorAll('.suggestions button').forEach(b=>b.onclick=()=>sendQuestion(b.textContent));

for(const id of ['consent','demo-mode']) document.getElementById(id).addEventListener('change',async()=>{
  await api('/api/settings',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({consent:document.getElementById('consent').checked,demo_mode:document.getElementById('demo-mode').checked})});
  await load();toast('Settings saved');
});

document.getElementById('delete-data').onclick=async()=>{
  if(!confirm('Delete all profile, skills, projects, achievements and documents?'))return;
  await api('/api/profile',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'',headline:'',bio:'',education:'',career_goals:'',approved:false})});
  for(const kind of ['skills','projects','achievements']) for(const item of state[kind]) await api(`/api/${kind}/${item.id}`,{method:'DELETE'});
  for(const item of state.documents) await api(`/api/documents/${item.id}`,{method:'DELETE'});
  await load();toast('Twin data deleted');
};

load();
