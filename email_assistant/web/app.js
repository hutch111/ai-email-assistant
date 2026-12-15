"use strict";
const $=id=>document.getElementById(id);
let token="",busy=false,state={authenticated:false,inbox:[],outbox:[],pending:null,history:[]};
function status(text,error=false){$("status").textContent=text;$("status").classList.toggle("error",error);}
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function formatted(text){const span=el("span","");const parts=text.split(/(\*\*[^*\n]+\*\*|\*[^*\n]+\*)/g);for(const part of parts){if(part.startsWith("**")&&part.endsWith("**")&&part.length>4)span.append(el("strong","",part.slice(2,-2)));else if(part.startsWith("*")&&part.endsWith("*")&&part.length>2)span.append(el("em","",part.slice(1,-1)));else span.append(document.createTextNode(part));}return span;}
async function post(path,body){const res=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json","X-Session-Token":token},body:JSON.stringify(body)});const data=await res.json();if(!res.ok)throw new Error(data.error||"Request failed");return data;}
function setBusy(value){busy=value;for(const id of ["login-button","reset"])$(id).disabled=busy;for(const id of ["refresh-inbox","send-chat","summarize","draft-jamie","chat-input"])$(id).disabled=busy||!state.authenticated||Boolean(state.pending);for(const id of ["approve","reject"])$(id).disabled=busy||!state.pending;document.querySelectorAll(".mail-item").forEach(e=>e.disabled=busy||Boolean(state.pending));}
function render(){
  $("auth-badge").textContent=state.authenticated?"Authenticated":"Locked";$("auth-badge").className="badge "+(state.authenticated?"unlocked":"locked");
  $("login-panel").hidden=state.authenticated;for(const id of ["conversation","shortcuts","chat-form"])$(id).hidden=!state.authenticated;
  $("inbox-count").textContent=state.inbox.length;$("mail-status").textContent=state.authenticated?(state.inbox.length?"Fictional messages available":"Ask Mailroom to read the inbox."):"Sign in to access sample messages.";
  $("inbox-list").replaceChildren();
  if(!state.inbox.length)$("inbox-list").append(el("div","empty-mail",state.authenticated?"Inbox not loaded":"✉   Inbox locked"));
  for(const m of state.inbox){
    const item=el("button","mail-item"),top=el("div","mail-top");item.type="button";
    top.append(el("span","avatar",m.from.split(" ").map(s=>s[0]).join("")),el("span","mail-name",m.from),el("span","mail-time",m.time));
    item.append(top,el("span","mail-subject",m.subject),el("span","mail-preview",m.body),el("span","tag",m.tag));
    item.addEventListener("click",()=>chat("Show me the full email from "+m.from+" about "+m.subject+"."));$("inbox-list").append(item);
  }
  $("out-count").textContent=state.outbox.length;$("outbox-list").replaceChildren();
  if(!state.outbox.length)$("outbox-list").append(el("p","muted","No approved sends yet."));
  for(const m of state.outbox){const card=el("div","outbox-card");card.append(el("strong","",m.subject),el("span","",m.to),el("p","muted",m.body));$("outbox-list").append(card);}
  $("conversation").replaceChildren();
  for(const m of state.history){const row=el("div","message "+m.role),bubble=el("div","bubble");bubble.append(el("span","msg-label",m.role==="user"?"You":"Mailroom"),m.role==="assistant"?formatted(m.text):el("span","",m.text));row.append(el("span","msg-avatar","✉"),bubble);$("conversation").append(row);}
  $("conversation").scrollTop=$("conversation").scrollHeight;
  $("review-empty").hidden=Boolean(state.pending);$("draft").hidden=!state.pending;$("review-badge").className="badge "+(state.pending?"locked":"");$("review-badge").textContent=state.pending?"Awaiting your decision":"No pending draft";
  if(state.pending){$("draft-to").textContent=state.pending.to;$("draft-subject").textContent=state.pending.subject;$("draft-body").textContent=state.pending.body;}
  setBusy(busy);
}
async function action(path,data,label){
  if(busy)return;setBusy(true);status(label);
  try{state=await post(path,data);render();
    status(state.pending?"Draft ready. Review it before approving.":path==="decision"?(data.decision==="approve"?"Approval processed. Check the simulated outbox.":"Draft rejected."):"Ready.");
    if(path==="login"&&!state.authenticated)status("Authentication failed. Use the fictional demo credentials.",true);
  }catch(e){status(e.message,true);}finally{setBusy(false);render();}
}
function chat(message){return action("chat",{message},"Mailroom is thinking…");}
async function newSession(){if(busy)return;setBusy(true);status("Starting a new sandbox…");try{const result=await post("session",{});token=result.token;state=result;render();status("");$("chat-input").value="";}catch(e){status(e.message,true);}finally{setBusy(false);render();}}
$("login-form").addEventListener("submit",e=>{e.preventDefault();action("login",{email:$("email").value,password:$("password").value},"Authenticating demo account…");});
$("chat-form").addEventListener("submit",e=>{e.preventDefault();const msg=$("chat-input").value.trim();if(msg&&!busy&&!state.pending){$("chat-input").value="";chat(msg);}});
$("refresh-inbox").addEventListener("click",()=>chat("Use check_inbox to read my sample inbox and summarize the messages."));
$("summarize").addEventListener("click",()=>chat("Summarize my sample inbox and highlight anything I should follow up on."));
$("draft-jamie").addEventListener("click",()=>chat("Draft a friendly reply to Jamie at jamie@example.com saying coffee next week sounds great and asking which day works. Then call send_email now with your draft so I can review it at the approval checkpoint."));
$("approve").addEventListener("click",()=>action("decision",{decision:"approve"},"Recording simulated send…"));
$("reject").addEventListener("click",()=>action("decision",{decision:"reject"},"Rejecting draft…"));
$("reset").addEventListener("click",newSession);
fetch("/api/status").then(r=>r.json()).then(d=>{$("model").textContent=d.model;}).catch(()=>{$("model").textContent="Unavailable";});
render();newSession();
