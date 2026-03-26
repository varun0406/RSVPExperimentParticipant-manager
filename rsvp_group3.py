from psychopy import visual, core, event
import random
import csv
import datetime
import os
from collections import Counter

# ------------------------------------------------------------
# RSVP Group 3 protocol
# - No sound
# - 300 total trials
# - 5 blocks x 60 trials
# - T1 positions: 7, 10, 13, 16
# - T2 lags: 1, 3, 6
# - 5 trials per (T1 position, lag) condition per block
# ------------------------------------------------------------

# -----------------------
# Group 3 constants
# -----------------------
GROUP_LABEL = "3"
ITEM_DURATION_MS = 100
ITEM_DURATION_S = ITEM_DURATION_MS / 1000.0
STREAM_ITEMS = 30
STREAM_DURATION_MS = STREAM_ITEMS * ITEM_DURATION_MS

TOTAL_TRIALS = 300
TOTAL_BLOCKS = 5
TRIALS_PER_BLOCK = 60

T1_POSITIONS = [7, 10, 13, 16]  # 1-based item positions in the stream
LAGS = [1, 3, 6]  # in items (100ms per item)
PER_BLOCK_PER_CONDITION = 5

DISTRACTORS = ['A', 'C', 'D', 'E', 'F', 'G', 'H', 'K', 'M', 'N', 'P', 'R', 'S', 'V', 'W', 'X', 'Y']
TARGETS = ['2', '3', '4', '5', '8', '9']


# -----------------------
# Experiment setup
# -----------------------
win = visual.Window(fullscr=True, color="black", units="height")
fixation = visual.TextStim(win, text="+", color="white", height=0.1)
stimulus = visual.TextStim(win, text="", color="white", height=0.1)
instr = visual.TextStim(
    win,
    text="Type the two target numbers (T1, T2).\nPress ENTER when done.",
    pos=(0, 0.3),
    color="white",
    height=0.05
)
response_display = visual.TextStim(win, text="", pos=(0, -0.2), color="yellow", height=0.08)
feedback_display = visual.TextStim(win, text="", pos=(0, 0.1), color="white", height=0.06)


# -----------------------
# Text screens
# -----------------------
welcome_txt = """Welcome to the experiment.

You will see a rapid stream of letters in the center of the screen.
Two numbers will appear in each stream.

Your task is to report both numbers in the order seen.

Press the SPACEBAR to continue."""

targets_txt = """Target numbers are selected from: 2, 3, 4, 5, 8, 9.
All letters are distractors and should be ignored.

Each item is shown for 100 ms.
Each stream contains 30 items (3000 ms total).

Press the SPACEBAR to continue."""

response_txt = """After each trial, type the two numbers you saw in order.
If you saw one number, type one number and press ENTER.
If you saw none, press ENTER.

Press the SPACEBAR to begin."""

break_txt = """You have completed a block.
Take a short self-paced break.

Press the SPACEBAR when ready for the next block."""

end_txt = """The experiment is complete.
Thank you for your participation.
Please wait for the experimenter's instructions."""


def show_text_screen(text, height=0.05):
    text_stim = visual.TextStim(win, text=text, wrapWidth=1.6, height=height, color="white")
    text_stim.draw()
    win.flip()
    key = event.waitKeys(keyList=["space", "escape"])[0]
    if key == "escape":
        win.close()
        core.quit()


# -----------------------
# Participant input
# -----------------------
name_prompt = visual.TextStim(win, text="Please type your name and press ENTER:", color="white", height=0.06)
name_display = visual.TextStim(win, text="", pos=(0, -0.2), color="yellow", height=0.08)

participant_name = ""
while True:
    name_prompt.draw()
    name_display.text = participant_name
    name_display.draw()
    win.flip()

    keys = event.getKeys()
    for key in keys:
        if key == "escape":
            win.close()
            core.quit()
        elif key == "return":
            if participant_name.strip() != "":
                break
        elif key == "backspace":
            participant_name = participant_name[:-1]
        else:
            if len(key) == 1:
                participant_name += key
    if "return" in keys and participant_name.strip() != "":
        break


# -----------------------
# Stream builder
# -----------------------
def build_stream_with_constraints(t1_idx, t2_idx, t1_val, t2_val):
    stream = [None] * STREAM_ITEMS

    for i in range(STREAM_ITEMS):
        choice = random.choice(DISTRACTORS)
        attempt = 0
        while (i > 0 and choice == stream[i - 1]) and attempt < 25:
            choice = random.choice(DISTRACTORS)
            attempt += 1
        stream[i] = choice

    def place_target(pos, val):
        if pos is None or not (0 <= pos < STREAM_ITEMS):
            return False

        for neighbor in (pos - 1, pos + 1):
            if 0 <= neighbor < STREAM_ITEMS and stream[neighbor] == val:
                replaced = False
                for _ in range(25):
                    cand = random.choice(DISTRACTORS)
                    if cand != val:
                        left_ok = neighbor - 1 < 0 or cand != stream[neighbor - 1]
                        right_ok = neighbor + 1 >= STREAM_ITEMS or cand != stream[neighbor + 1]
                        if left_ok and right_ok:
                            stream[neighbor] = cand
                            replaced = True
                            break
                if not replaced:
                    return False

        stream[pos] = val
        if (pos > 0 and stream[pos] == stream[pos - 1]) or (pos < STREAM_ITEMS - 1 and stream[pos] == stream[pos + 1]):
            return False
        return True

    if not place_target(t1_idx, t1_val):
        return None
    if not place_target(t2_idx, t2_val):
        return None

    for i in range(1, STREAM_ITEMS):
        if stream[i] == stream[i - 1]:
            return None
    return stream


# -----------------------
# Trial generation
# -----------------------
def t1_onset_from_position_ms(t1_position):
    # 1-based position mapping: pos 1 at 0ms, pos 7 at 600ms, etc.
    return (t1_position - 1) * ITEM_DURATION_MS


def create_block_trials():
    all_trials = []
    trial_num = 1

    for block_num in range(1, TOTAL_BLOCKS + 1):
        block_trials = []
        for t1_pos in T1_POSITIONS:
            for lag in LAGS:
                t1_idx = t1_pos - 1
                t2_idx = t1_idx + lag
                assert 0 <= t1_idx < STREAM_ITEMS, f"Invalid T1 index for position {t1_pos}"
                assert 0 <= t2_idx < STREAM_ITEMS, f"Invalid T2 index for condition T1={t1_pos}, lag={lag}"

                for _ in range(PER_BLOCK_PER_CONDITION):
                    t1_val = random.choice(TARGETS)
                    t2_val = random.choice(TARGETS)
                    while t2_val == t1_val:
                        t2_val = random.choice(TARGETS)

                    block_trials.append({
                        "trial_num": None,  # assigned after block shuffle
                        "phase": "main",
                        "trial_type": "group3",
                        "block": f"Block_{block_num}",
                        "T1_position": t1_pos,
                        "T2_position": t2_idx + 1,  # store 1-based for reporting
                        "onset": t1_onset_from_position_ms(t1_pos),
                        "lag": lag,
                        "T1_val": t1_val,
                        "T2_val": t2_val,
                    })

        random.shuffle(block_trials)
        assert len(block_trials) == TRIALS_PER_BLOCK, (
            f"Block {block_num} has {len(block_trials)} trials, expected {TRIALS_PER_BLOCK}"
        )

        for trial in block_trials:
            trial["trial_num"] = trial_num
            trial_num += 1
            all_trials.append(trial)

    assert len(all_trials) == TOTAL_TRIALS, f"Total trials mismatch: {len(all_trials)} vs {TOTAL_TRIALS}"
    return all_trials


def validate_distribution(all_trials):
    assert len(all_trials) == TOTAL_TRIALS, f"Expected {TOTAL_TRIALS} trials, found {len(all_trials)}"

    # Block-level checks
    for block_num in range(1, TOTAL_BLOCKS + 1):
        block_name = f"Block_{block_num}"
        block_trials = [t for t in all_trials if t["block"] == block_name]
        assert len(block_trials) == TRIALS_PER_BLOCK, (
            f"{block_name} has {len(block_trials)} trials, expected {TRIALS_PER_BLOCK}"
        )

        cond_counts = Counter((t["T1_position"], t["lag"]) for t in block_trials)
        for t1_pos in T1_POSITIONS:
            for lag in LAGS:
                count = cond_counts[(t1_pos, lag)]
                assert count == PER_BLOCK_PER_CONDITION, (
                    f"{block_name} condition (T1={t1_pos}, lag={lag}) has {count}, "
                    f"expected {PER_BLOCK_PER_CONDITION}"
                )

    # Overall checks
    overall_t1 = Counter(t["T1_position"] for t in all_trials)
    for t1_pos in T1_POSITIONS:
        assert overall_t1[t1_pos] == 75, f"T1 position {t1_pos} has {overall_t1[t1_pos]}, expected 75"

    overall_t1_lag = Counter((t["T1_position"], t["lag"]) for t in all_trials)
    for t1_pos in T1_POSITIONS:
        for lag in LAGS:
            assert overall_t1_lag[(t1_pos, lag)] == 25, (
                f"(T1={t1_pos}, lag={lag}) has {overall_t1_lag[(t1_pos, lag)]}, expected 25"
            )

    print("=== Group 3 condition summary ===")
    print(f"Total trials: {len(all_trials)}")
    for block_num in range(1, TOTAL_BLOCKS + 1):
        block_name = f"Block_{block_num}"
        block_trials = [t for t in all_trials if t["block"] == block_name]
        cond_counts = Counter((t["T1_position"], t["lag"]) for t in block_trials)
        print(f"{block_name}:")
        for t1_pos in T1_POSITIONS:
            line = []
            for lag in LAGS:
                line.append(f"T1={t1_pos}/L{lag}:{cond_counts[(t1_pos, lag)]}")
            print("  " + "  ".join(line))


# -----------------------
# CSV helpers
# -----------------------
def write_all_trial_details(all_trials, writer, fhandle):
    for trial in all_trials:
        row = [
            participant_name,          # 0
            GROUP_LABEL,               # 1
            trial["trial_num"],        # 2
            trial["phase"],            # 3
            trial["trial_type"],       # 4
            trial["block"],            # 5
            trial["T1_position"],      # 6
            trial["T2_position"],      # 7
            trial["onset"],            # 8
            trial["lag"],              # 9
            trial["T1_val"],           # 10
            trial["T2_val"],           # 11
            "",                        # 12 Response
            "",                        # 13 T1_correct
            "",                        # 14 T2_correct
            "",                        # 15 RT
            "",                        # 16 Order
            "",                        # 17 T1_seen
            "",                        # 18 T2_seen
        ]
        writer.writerow(row)
    fhandle.flush()
    return len(all_trials)


def update_csv_row(filename, trial_num, response, t1_correct, t2_correct, rt):
    import io
    import tempfile

    for _ in range(3):
        with open(filename, "r", newline="", encoding="utf-8") as f_in:
            lines = f_in.readlines()

        if trial_num >= len(lines):
            continue

        reader = csv.reader(io.StringIO(lines[trial_num]))
        try:
            row = next(reader)
        except StopIteration:
            row = []

        while len(row) < 19:
            row.append("")

        row[12] = response
        row[13] = t1_correct
        row[14] = t2_correct
        row[15] = rt

        t1_val = str(row[10]) if row[10] is not None else ""
        t2_val = str(row[11]) if row[11] is not None else ""
        resp_str = str(response or "")

        try:
            t1_corr_num = int(t1_correct)
        except (TypeError, ValueError):
            t1_corr_num = 0

        try:
            t2_corr_num = int(t2_correct)
        except (TypeError, ValueError):
            t2_corr_num = 0

        order = 1 if (t1_corr_num == 1 and t2_corr_num == 1) else 0
        t1_seen = 1 if (t1_val and t1_val in resp_str) else 0
        t2_seen = 1 if (t2_val and t2_val in resp_str) else 0

        row[16] = str(order)
        row[17] = str(t1_seen)
        row[18] = str(t2_seen)

        output = io.StringIO()
        row_writer = csv.writer(output, lineterminator="\n")
        row_writer.writerow(row)
        lines[trial_num] = output.getvalue()

        dir_name = os.path.dirname(filename) or "."
        with tempfile.NamedTemporaryFile("w", delete=False, dir=dir_name, newline="", encoding="utf-8") as f_tmp:
            f_tmp.writelines(lines)
            f_tmp.flush()
            os.fsync(f_tmp.fileno())
            tmp_name = f_tmp.name

        os.replace(tmp_name, filename)
        return


# -----------------------
# Trial runtime
# -----------------------
def run_trial(trial, trial_num, filename):
    fixation.draw()
    win.flip()
    core.wait(0.5)

    t1_idx = trial["T1_position"] - 1
    t2_idx = trial["T2_position"] - 1
    lag = trial["lag"]
    assert t2_idx - t1_idx == lag, (
        f"Position/lag mismatch trial {trial_num}: T1={trial['T1_position']}, "
        f"T2={trial['T2_position']}, lag={lag}"
    )

    attempts, stream = 0, None
    while attempts < 50 and stream is None:
        t1_val = trial.get("T1_val", random.choice(TARGETS))
        t2_val = trial.get("T2_val", random.choice(TARGETS))
        if abs(t2_idx - t1_idx) == 1 and t1_val == t2_val:
            attempts += 1
            continue
        stream = build_stream_with_constraints(t1_idx, t2_idx, t1_val, t2_val)
        attempts += 1

    if stream is None:
        stream = [random.choice(DISTRACTORS) for _ in range(STREAM_ITEMS)]
        for i in range(1, STREAM_ITEMS):
            if stream[i] == stream[i - 1]:
                for _ in range(25):
                    cand = random.choice(DISTRACTORS)
                    if cand != stream[i - 1]:
                        stream[i] = cand
                        break
        stream[t1_idx] = trial.get("T1_val", random.choice(TARGETS))
        stream[t2_idx] = trial.get("T2_val", random.choice(TARGETS))

    trial_clock = core.Clock()
    for idx in range(STREAM_ITEMS):
        scheduled = idx * ITEM_DURATION_S
        while trial_clock.getTime() < scheduled:
            core.wait(0.001)

        stimulus.text = stream[idx]
        stimulus.draw()
        win.flip()

        display_end = scheduled + ITEM_DURATION_S
        while trial_clock.getTime() < display_end:
            core.wait(0.001)

    response_keys = []
    rt_clock = core.Clock()
    while True:
        instr.draw()
        response_display.text = "".join(response_keys)
        response_display.draw()
        win.flip()

        keys = event.getKeys(timeStamped=rt_clock)
        enter_time = None

        for key, t in keys:
            if key == "escape":
                win.close()
                core.quit()
            elif key == "backspace":
                if response_keys:
                    response_keys.pop()
            elif key == "return":
                enter_time = t if enter_time is None else enter_time
            else:
                if len(key) == 1 and key.isdigit() and len(response_keys) < 2:
                    response_keys.append(key)

        if enter_time is not None:
            response = "".join(response_keys)[:2]
            shown_t1 = stream[t1_idx]
            shown_t2 = stream[t2_idx]

            has_first = len(response) >= 1
            has_second = len(response) >= 2
            t1_correct = 1 if (has_first and response[0] == shown_t1) else 0
            t2_correct = 1 if (has_second and response[1] == shown_t2) else 0
            rt = round(enter_time, 3)

            if t1_correct == 1 and t2_correct == 1:
                feedback_display.text = "Correct!"
                feedback_display.color = "green"
            else:
                feedback_display.text = "Incorrect"
                feedback_display.color = "red"

            instr.draw()
            response_display.text = response
            response_display.draw()
            feedback_display.draw()
            win.flip()
            core.wait(1.0)

            update_csv_row(filename, trial_num, response, t1_correct, t2_correct, rt)
            return


# -----------------------
# Run experiment
# -----------------------
show_text_screen(welcome_txt)
show_text_screen(targets_txt)
show_text_screen(response_txt)

all_trials = create_block_trials()
validate_distribution(all_trials)

timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
safe_name = "".join(c for c in participant_name if c.isalnum() or c in (" ", "_")).strip()
if not safe_name:
    safe_name = "participant"

filename = f"RSVP_group3_results_{safe_name}_{timestamp}.csv"
i = 1
basefn = filename
while os.path.exists(filename):
    filename = basefn.replace(".csv", f"_{i}.csv")
    i += 1

f = open(filename, "w", newline="", encoding="utf-8")
writer = csv.writer(f)
writer.writerow([
    "Participant name", "Group", "Trial number", "Phase", "Trial type", "Block number",
    "T1_position", "T2_position", "T1 onset (ms)", "Lag",
    "T1_val", "T2_val",
    "Response", "T1_correct", "T2_correct", "RT",
    "Order", "T1_seen", "T2_seen"
])
f.flush()

written = write_all_trial_details(all_trials, writer, f)
print(f"Written {written} Group 3 trial rows to CSV")

try:
    f.close()
except Exception:
    pass

for block_num in range(1, TOTAL_BLOCKS + 1):
    block_trials = [t for t in all_trials if t["block"] == f"Block_{block_num}"]
    assert len(block_trials) == TRIALS_PER_BLOCK, (
        f"Block {block_num} has {len(block_trials)} trials, expected {TRIALS_PER_BLOCK}"
    )

    for trial in block_trials:
        run_trial(trial, trial["trial_num"], filename)

    if block_num < TOTAL_BLOCKS:
        show_text_screen(break_txt)

show_text_screen(end_txt)
win.close()
core.quit()
