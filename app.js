const backendUrl = (window.BACKEND_URL || "").trim();
const $ = id => document.getElementById(id);
const glyph = {K:"♔",Q:"♕",R:"♖",B:"♗",N:"♘",P:"♙",k:"♚",q:"♛",r:"♜",b:"♝",n:"♞",p:"♟"};
let game = {mode:null,id:null,room:null,color:"white",fen:null,legal:[],selected:null,over:false};
let socket = null;

function setConnection(message){ $("connection").textContent = message; }
if (!backendUrl || backendUrl.includes("GANTI-DENGAN-URL-RENDER")) {
  setConnection("URL backend belum diatur. Ikuti README untuk memasukkan URL Render.");
} else {
  socket = io(backendUrl, {transports:["websocket","polling"], reconnection:true});
  socket.on("connect",()=>setConnection("Server terhubung ✓"));
  socket.on("disconnect",()=>setConnection("Koneksi terputus. Mencoba menghubungkan ulang..."));
  socket.on("connect_error",()=>setConnection("Server belum merespons. Coba lagi beberapa saat."));
  socket.on("game_started",start);
  socket.on("room_created",start);
  socket.on("state_update",data=>{
    game.fen=data.fen;game.legal=data.legal;game.over=data.game_over;game.selected=null;
    $("feedback").textContent=data.game_over?"Hasil: "+data.result:data.message||"";
    draw();
  });
  socket.on("opponent_joined",data=>{$("feedback").textContent=data.message;});
  socket.on("opponent_left",data=>{$("feedback").textContent=data.message;});
  socket.on("error_message",data=>{$("feedback").textContent=data.message;});
}
function ensureSocket(){if(!socket||!socket.connected){setConnection("Belum terhubung ke server. Tunggu koneksi atau periksa URL backend.");return false;}return true;}
function parseFen(fen){
  const rows=fen.split(" ")[0].split("/"),out=[];
  for(const row of rows){const line=[];for(const c of row){if(/[1-8]/.test(c)){for(let i=0;i<Number(c);i++)line.push(".");}else line.push(c);}out.push(...line);}
  return out;
}
function squareName(index){return "abcdefgh"[index%8]+(8-Math.floor(index/8));}
function draw(){
  if(!game.fen)return;
  const pieces=parseFen(game.fen),board=$("board");board.innerHTML="";
  const blackView=game.color==="black";
  for(let view=0;view<64;view++){
    const index=blackView?63-view:view,piece=pieces[index],name=squareName(index);
    const btn=document.createElement("button");
    btn.className="square "+(((Math.floor(index/8)+index%8)%2===0)?"light":"dark");
    btn.type="button";btn.textContent=glyph[piece]||"";btn.setAttribute("aria-label",name+" "+(piece==="."?"kosong":piece));
    if(game.selected===name)btn.classList.add("selected");
    const target=game.selected&&game.legal.some(m=>m.slice(0,2)===game.selected+name);
    if(target)btn.classList.add(piece==="."?"target":"capture");
    btn.addEventListener("click",()=>clickSquare(name,piece));board.appendChild(btn);
  }
  const turn=game.fen.split(" ")[1]==="w"?"white":"black";
  $("status").textContent=game.over?"Permainan selesai":(turn===game.color?"Giliran kamu":"Giliran lawan");
}
function showGame(){$("menu").classList.add("hidden");$("game").classList.remove("hidden");}
function start(data){
  game.mode=data.mode;game.id=data.game_id||null;game.room=data.room||null;game.color=data.color;
  game.fen=data.fen;game.legal=data.legal;game.selected=null;game.over=data.game_over;
  $("modeLabel").textContent=game.mode==="ai"?"LAWAN AI":"MULTIPLAYER ONLINE";
  $("roomLine").textContent=game.room?"Kode room: "+game.room+" · Bagikan ke teman":"";
  $("feedback").textContent=data.message||"Pilih bidak, lalu pilih kotak tujuan.";
  showGame();draw();
}
function clickSquare(name,piece){
  if(game.over)return;
  const turn=game.fen.split(" ")[1]==="w"?"white":"black";
  if(turn!==game.color){$("feedback").textContent="Tunggu giliran kamu.";return;}
  if(!game.selected){
    if(piece==="."||((piece===piece.toUpperCase())!==(game.color==="white"))){$("feedback").textContent="Pilih bidak milikmu.";return;}
    game.selected=name;draw();return;
  }
  if(name===game.selected){game.selected=null;draw();return;}
  let legal=game.legal.find(m=>m.slice(0,4)===game.selected+name);
  if(!legal){if(piece!=="."&&((piece===piece.toUpperCase())===(game.color==="white"))){game.selected=name;draw();return;}$("feedback").textContent="Langkah tidak legal.";return;}
  if(legal.length===5)legal=legal.slice(0,4)+"q";
  const payload={mode:game.mode,uci:legal};
  if(game.mode==="ai")payload.game_id=game.id;else payload.room=game.room;
  socket.emit("make_move",payload);game.selected=null;draw();
}
$("aiBtn").onclick=()=>{if(ensureSocket())socket.emit("new_ai_game");};
$("createBtn").onclick=()=>{if(ensureSocket())socket.emit("create_room");};
$("joinBtn").onclick=()=>{if(ensureSocket())socket.emit("join_room",{code:$("roomInput").value});};
$("menuBtn").onclick=()=>{game={mode:null,id:null,room:null,color:"white",fen:null,legal:[],selected:null,over:false};$("game").classList.add("hidden");$("menu").classList.remove("hidden");};
$("newBtn").onclick=()=>{if(ensureSocket()){if(game.mode==="ai")socket.emit("new_ai_game");else socket.emit("create_room");}};
