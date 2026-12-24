import os
import secrets
import string
import threading
import shutil

import chess
import chess.engine
from flask import Flask, jsonify, request
from flask_socketio import SocketIO, emit, join_room

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(32))

frontend_origin = os.environ.get("FRONTEND_ORIGIN", "*").strip()
allowed_origins = "*" if frontend_origin == "*" else [x.strip() for x in frontend_origin.split(",") if x.strip()]
socketio = SocketIO(
    app,
    cors_allowed_origins=allowed_origins,
    async_mode="threading",
    ping_timeout=60,
    ping_interval=25,
)

STOCKFISH_PATH = os.environ.get("STOCKFISH_PATH") or shutil.which("stockfish") or "/usr/games/stockfish"
AI_THINK_TIME = float(os.environ.get("AI_THINK_TIME", "0.25"))

lock = threading.RLock()
ai_games = {}
online_rooms = {}

def board_state(board, message=""):
    return {
        "fen": board.fen(),
        "turn": "white" if board.turn == chess.WHITE else "black",
        "legal": [m.uci() for m in board.legal_moves],
        "check": board.is_check(),
        "checkmate": board.is_checkmate(),
        "stalemate": board.is_stalemate(),
        "game_over": board.is_game_over(),
        "result": board.result() if board.is_game_over() else "",
        "message": message,
    }

def random_code(length=6):
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))

def stockfish_move(board):
    if not os.path.isfile(STOCKFISH_PATH) or not os.access(STOCKFISH_PATH, os.X_OK):
        raise RuntimeError("Stockfish belum tersedia di server. Periksa instalasi backend.")
    with chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH) as engine:
        return engine.play(board, chess.engine.Limit(time=AI_THINK_TIME)).move

@app.get("/")
def health():
    return jsonify({"name": "CRACK ZERO CHESS API", "status": "online"})

@socketio.on("new_ai_game")
def new_ai_game():
    with lock:
        game_id = secrets.token_urlsafe(9)
        board = chess.Board()
        ai_games[game_id] = {"board": board, "sid": request.sid}
    emit("game_started", {
        "mode": "ai", "game_id": game_id, "color": "white",
        **board_state(board, "Kamu putih. AI bermain hitam.")
    })

@socketio.on("create_room")
def create_room():
    with lock:
        code = random_code()
        while code in online_rooms:
            code = random_code()
        board = chess.Board()
        online_rooms[code] = {"board": board, "players": {"white": request.sid, "black": None}}
        join_room(code)
    emit("room_created", {
        "code": code, "color": "white",
        **board_state(board, "Kamu putih. Bagikan kode ke teman.")
    })

@socketio.on("join_room")
def handle_join_room(data):
    code = str((data or {}).get("code", "")).strip().upper()
    with lock:
        game = online_rooms.get(code)
        if not game:
            emit("error_message", {"message": "Room tidak ditemukan. Periksa kode room."})
            return
        if game["players"]["black"] is not None:
            emit("error_message", {"message": "Room sudah penuh."})
            return
        game["players"]["black"] = request.sid
        join_room(code)
        state = board_state(game["board"], "Teman bergabung. Putih jalan dulu.")
    socketio.emit("game_started", {
        "mode": "online", "room": code, "color": "black", **state
    }, to=request.sid)
    socketio.emit("opponent_joined", {
        "message": "Teman sudah bergabung. Putih jalan dulu.", **state
    }, to=code, include_self=False)

@socketio.on("make_move")
def make_move(data):
    data = data or {}
    mode = data.get("mode")
    uci = str(data.get("uci", "")).lower().strip()
    sid = request.sid

    with lock:
        if mode == "ai":
            game = ai_games.get(data.get("game_id"))
            if not game or game["sid"] != sid:
                emit("error_message", {"message": "Game AI tidak ditemukan. Mulai game baru."})
                return
            board = game["board"]
            if board.turn != chess.WHITE:
                emit("error_message", {"message": "Tunggu giliran AI."})
                return
            try:
                move = chess.Move.from_uci(uci)
            except ValueError:
                emit("error_message", {"message": "Format langkah tidak valid."})
                return
            if move not in board.legal_moves:
                emit("error_message", {"message": "Langkah tidak legal."})
                return
            board.push(move)
            if not board.is_game_over():
                try:
                    board.push(stockfish_move(board))
                except Exception as exc:
                    board.pop()
                    emit("error_message", {"message": str(exc)})
                    return
            emit("state_update", board_state(board, "Langkah diperbarui."))
            return

        if mode == "online":
            code = str(data.get("room", "")).upper()
            game = online_rooms.get(code)
            if not game:
                emit("error_message", {"message": "Room tidak ditemukan."})
                return
            board = game["board"]
            color = "white" if game["players"]["white"] == sid else "black" if game["players"]["black"] == sid else None
            if color is None:
                emit("error_message", {"message": "Kamu bukan pemain di room ini."})
                return
            expected = "white" if board.turn == chess.WHITE else "black"
            if color != expected:
                emit("error_message", {"message": "Belum giliran kamu."})
                return
            try:
                move = chess.Move.from_uci(uci)
            except ValueError:
                emit("error_message", {"message": "Format langkah tidak valid."})
                return
            if move not in board.legal_moves:
                emit("error_message", {"message": "Langkah tidak legal."})
                return
            board.push(move)
            state = board_state(board, "Langkah diperbarui.")
        else:
            emit("error_message", {"message": "Mode permainan tidak dikenal."})
            return

    socketio.emit("state_update", state, to=code)

@socketio.on("disconnect")
def disconnected():
    sid = request.sid
    with lock:
        for code, game in list(online_rooms.items()):
            if sid in game["players"].values():
                socketio.emit("opponent_left", {"message": "Lawan terputus dari server."}, to=code)
        for game_id, game in list(ai_games.items()):
            if game["sid"] == sid:
                ai_games.pop(game_id, None)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    socketio.run(app, host="0.0.0.0", port=port, allow_unsafe_werkzeug=True)
