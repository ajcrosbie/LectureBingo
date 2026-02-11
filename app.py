import streamlit as st
import time
import random
from dataclasses import dataclass, field

st.set_page_config(layout="wide")

st.markdown("""
<style>
div.stButton > button {
    height: 100px;
    padding: 6px;
    white-space: normal !important;
    word-wrap: break-word !important;
    overflow-wrap: break-word !important;
    text-align: center;
    display: flex;
    align-items: center;
    justify-content: center;
}
</style>
""", unsafe_allow_html=True)

# -------------------- Load bingo tiles --------------------

def load_tiles():
    with open("tiles.txt") as f:
        return [line.strip() for line in f if line.strip()]

ALL_TILES = load_tiles()

# -------------------- Shared lecture state (RAM only) --------------------

@dataclass
class Player:
    name: str
    grid: list[str] = field(default_factory=list)
    ticks: set[int] = field(default_factory=set)
    finished: bool = False
    finish_time: float | None = None

class LectureState:
    def __init__(self):
        self.players: dict[str, Player] = {}
        self.win_order: list[str] = []
        self.start_time: float | None = None  # first player join time

@st.cache_resource
def get_state():
    return LectureState()

STATE = get_state()

# -------------------- Helper functions --------------------

def add_player(name: str):
    base = name.strip()
    if base == "":
        return None

    candidate = base
    i = 2
    while candidate in STATE.players:
        candidate = f"{base} ({i})"
        i += 1

    # assign random 5x5 board
    chosen = random.sample(ALL_TILES, 24)

    # Insert FREE space at centre (index 12)
    grid = chosen[:12] + ["FREE SPACE"] + chosen[12:]

    STATE.players[candidate] = Player(
        name=candidate,
        grid=grid
    )

    if STATE.start_time is None:
        STATE.start_time = time.time()

    return candidate


def check_bingo(ticks: set[int]) -> bool:
    # Rows
    for r in range(5):
        if all(r * 5 + c in ticks for c in range(5)):
            return True
    # Columns
    for c in range(5):
        if all(r * 5 + c in ticks for r in range(5)):
            return True
    # Diagonals
    if all(i * 6 in ticks for i in range(5)):
        return True
    if all(4 + i * 4 in ticks for i in range(5)):
        return True
    return False

# -------------------- Session defaults --------------------

if "name" not in st.session_state:
    st.session_state.name = None

# -------------------- UI --------------------

st.title("Lecture Bingo")

# --- Join ---
if st.session_state.name is None:
    name = st.text_input("Enter your name")
    if st.button("Join") and name:
        actual_name = add_player(name)
        if actual_name:
            st.session_state.name = actual_name
            st.rerun()

else:
    player = STATE.players[st.session_state.name]

    st.write(f"Joined as {player.name}")
    st.write(f"Players connected: {len(STATE.players)}")

    # -------------------- Bingo Grid --------------------

    st.subheader("Your Bingo Grid")
    for row in range(5):
        cols = st.columns(5)
        for col in range(5):
            i = row * 5 + col
            tile = player.grid[i]
            is_tick = i in player.ticks
    
            label = f"✅ {tile}" if is_tick else tile
    
            if cols[col].button(
                label,
                key=f"tile_{i}_{player.name}",
                use_container_width=True  # critical
            ):
                if i in player.ticks:
                    player.ticks.remove(i)
                else:
                    player.ticks.add(i)
    
                has_bingo = check_bingo(player.ticks)
    
                if has_bingo and not player.finished:
                    player.finished = True
                    player.finish_time = time.time()
                    STATE.win_order.append(player.name)
    
                elif not has_bingo and player.finished:
                    player.finished = False
                    player.finish_time = None
                    if player.name in STATE.win_order:
                        STATE.win_order.remove(player.name)
    
                st.rerun()
    # -------------------- Leaderboard --------------------

    st.subheader("Leaderboard")

    if st.button("Refresh Leaderboard"):
        st.rerun()

    if not STATE.win_order:
        st.write("No completed bingos yet.")
    else:
        for i, name in enumerate(STATE.win_order, start=1):
            p = STATE.players[name]
            if p.finish_time and STATE.start_time:
                elapsed = p.finish_time - STATE.start_time
                st.write(f"{i}. {name} — {elapsed:.1f}s")

