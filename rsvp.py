from psychopy import visual, core, event, sound, prefs
import random, csv, datetime, os
import json, time
import requests
import sounddevice as sd

# -------------------------------------
# AUDIO DEVICE SELECTION SCREEN
# -------------------------------------

# Make a temporary window just for selection (fullscreen, same units as main)
select_win = visual.Window(fullscr=True, color="black", units="height")

# Query all audio devices
devices = sd.query_devices()

# Keep only output-capable devices
output_devices = [d for d in devices if d.get("max_output_channels", 0) > 0]

if not output_devices:
    selected_device_name = None
else:
    # Build menu text
    menu_lines = ["Select Audio Output Device:", ""]
    for idx, dev in enumerate(output_devices):
        menu_lines.append(f"{idx+1}. {dev['name']}")
    menu_lines.append("")
    menu_lines.append("Press the number corresponding to the speaker.")
    menu_text = "\n".join(menu_lines)

    text = visual.TextStim(select_win, text=menu_text, color="white", height=0.05, wrapWidth=1.5)
    text.draw()
    select_win.flip()

    selected_device_name = None
    while selected_device_name is None:
        keys = event.getKeys()
        for key in keys:
            if key.isdigit():
                num = int(key)
                if 1 <= num <= len(output_devices):
                    selected_device_name = output_devices[num-1]['name']
                    break
            elif key == "escape":
                select_win.close()
                core.quit()

    # Store preference BEFORE creating any sound objects
    prefs.hardware["audioLib"] = ["ptb"]          # Prefer PTB for timing
    prefs.hardware["audioDevice"] = selected_device_name

    # Confirmation screen
    confirm = visual.TextStim(
        select_win,
        text=f"Selected device:\n{selected_device_name}\n\nPress SPACE to continue.",
        color="white",
        height=0.06,
        wrapWidth=1.5,
    )
    confirm.draw()
    select_win.flip()
    event.waitKeys(keyList=["space", "escape"])

# Close the selection window before opening the main fullscreen window
try:
    select_win.close()
except Exception:
    pass
core.wait(0.2)

# -----------------------
# Experiment Setup (fullscreen)
# -----------------------
win = visual.Window(fullscr=True, color="black", units="height")
fixation = visual.TextStim(win, text="+", color="white", height=0.1)
stimulus = visual.TextStim(win, text="", color="white", height=0.1)
instr = visual.TextStim(win, text="Type the two target numbers (T1, T2).\nPress ENTER when done.",
                        pos=(0,0.3), color="white", height=0.05)
response_display = visual.TextStim(win, text="", pos=(0,-0.2), color="yellow", height=0.08)
feedback_display = visual.TextStim(win, text="", pos=(0,0.1), color="white", height=0.06)
beep = sound.Sound('C', secs=0.1)  # change if needed

# -----------------------
# Instruction screens (Screens 1-7)
# -----------------------
welcome_txt = """Welcome to the experiment.

You will see a series of letters appear rapidly in the centre of the screen. Your task is to identify two specific numbers hidden within this stream.

Please read all instructions carefully. When you are ready, press the SPACEBAR to continue."""
targets_txt = """The targets you are looking for are two numbers between 1 and 9.
All other letters you see are distractors and should be ignored.
The two targets will never be the same number in a single trial.
A small cross will appear in the centre of the screen before each trial to help you focus.

Press the SPACEBAR to continue."""
response_txt = """After each trial, a response screen will appear.
You will be asked to report the two numbers you saw by typing them in order.
It is important that you report the numbers in the order you saw them. First, type the number you saw first (T1), then the number you saw second (T2).
If you saw only one number, type that number and press ENTER.
If you saw no numbers, just press ENTER to proceed.

Please try your best to report the numbers in the correct sequence.
Press the SPACEBAR to continue."""
training_goal_txt = """The experiment is about to begin with a short practice round.
In this practice round, the first number (T1) will appear exactly when you hear a sound beep. The second number (T2) will follow T1.

Press the SPACEBAR to begin the practice trials."""
main_start_txt = """The practice round is over. The main experiment will now begin.
The task remains the same.
You will still hear the sound cue, and you should continue to expect the numbers in the same pattern as in the practice trials.
Regardless of when the numbers appear, you must always try your best to report the numbers you saw, and in the correct order.
There will be a few short breaks during the experiment.

Press the SPACEBAR to begin."""
break_txt = """You have now completed a block of trials.
Please take a short, self-paced break.
When you are ready to continue with the next block, press the SPACEBAR."""
end_txt = """The experiment is now complete.
Thank you for your participation.
Please wait for the experimenter's instructions."""

def show_text_screen(text, height=0.05):
    stim = visual.TextStim(win, text=text, wrapWidth=1.6, height=height, color="white")
    stim.draw()
    win.flip()
    key = event.waitKeys(keyList=["space", "escape"])[0]
    if key == "escape":
        win.close(); core.quit()

# -----------------------
# Stimulus sets
# -----------------------
distractors = ['A','C','D','E','F','G','H','K','M','N','P','R','S','V','W','X','Y']
targets = ['2','3','4','5','8','9']

# -----------------------
# Participant name input
# -----------------------
name_prompt = visual.TextStim(win, text="Please type your name and press ENTER:", color="white", height=0.06)
name_display = visual.TextStim(win, text="", pos=(0,-0.2), color="yellow", height=0.08)

participant_name = ""
while True:
    name_prompt.draw()
    name_display.text = participant_name
    name_display.draw()
    win.flip()

    keys = event.getKeys()
    for key in keys:
        if key == 'escape':
            core.quit()
        elif key == 'return':
            if participant_name.strip() != "":
                break
        elif key == 'backspace':
            participant_name = participant_name[:-1]
        else:
            if len(key) == 1:
                participant_name += key
    if 'return' in keys and participant_name.strip() != "":
        break

# Show initial instructions (Screens 1-4) BEFORE training phase
show_text_screen(welcome_txt)
show_text_screen(targets_txt)
show_text_screen(response_txt)
show_text_screen(training_goal_txt)

# -----------------------
# Trial generation (returns separate lists)
# -----------------------
def generate_trials():
    training = []
    expected = []
    early = []
    late = []

    # Training phase: 18 trials (6 per lag)
    for lag in [1,3,6]:
        for _ in range(6):
            training.append({"phase":"training","trial_type":"training","onset":2000,"lag":lag})

    # Main expected: 240 trials (80 per lag)
    for lag in [1,3,6]:
        for _ in range(80):
            expected.append({"phase":"main_expected","trial_type":"expected","onset":2000,"lag":lag})

    # Main early: 30 trials with specific onset times and lag distribution
    early_onsets = [1500, 1600, 1700]
    early_distribution = [
        # 1500ms: 3+4+3 = 10 trials
        (1500, 1, 3), (1500, 3, 4), (1500, 6, 3),
        # 1600ms: 4+3+3 = 10 trials  
        (1600, 1, 4), (1600, 3, 3), (1600, 6, 3),
        # 1700ms: 3+3+4 = 10 trials
        (1700, 1, 3), (1700, 3, 3), (1700, 6, 4)
    ]
    
    for onset, lag, count in early_distribution:
        for _ in range(count):
            early.append({"phase":"main_early","trial_type":"early","onset":onset,"lag":lag})

    # Main late: 30 trials with specific onset times and lag distribution
    late_onsets = [2300, 2400, 2500]
    late_distribution = [
        # 2300ms: 3+4+3 = 10 trials
        (2300, 1, 3), (2300, 3, 4), (2300, 6, 3),
        # 2400ms: 4+3+3 = 10 trials
        (2400, 1, 4), (2400, 3, 3), (2400, 6, 3),
        # 2500ms: 3+3+4 = 10 trials
        (2500, 1, 3), (2500, 3, 3), (2500, 6, 4)
    ]
    
    for onset, lag, count in late_distribution:
        for _ in range(count):
            late.append({"phase":"main_late","trial_type":"late","onset":onset,"lag":lag})

    # shuffle trainingw
    random.shuffle(training)

    # combine main pools and constrained-shuffle (no two violations adjacent)
    main = expected + early + late

    def is_valid(seq):
        # Check that no two consecutive trials are both early or both late
        # Also prevent early-late or late-early consecutive pairs
        for i in range(1, len(seq)):
            current_type = seq[i]["trial_type"]
            prev_type = seq[i-1]["trial_type"]
            
            # If both are violations (early or late), they can't be consecutive
            if current_type in ["early", "late"] and prev_type in ["early", "late"]:
                return False
        return True

    # Use systematic placement instead of random shuffling
    print("Using systematic placement algorithm...")
    main = create_valid_sequence_systematic(main)
    
    # Final validation and reporting
    validate_and_report_sequence(main)

    return training, main

def create_valid_sequence_systematic(trials):
    """
    Build a main sequence that maximizes spacing between violation trials (early/late)
    by distributing them as evenly as possible among expected trials. This avoids any
    large contiguous block of expected trials at the end.
    """
    # Separate trials by type
    expected_trials = [t for t in trials if t["trial_type"] == "expected"]
    violation_trials = [t for t in trials if t["trial_type"] in ["early", "late"]]
    
    # Shuffle within categories
    random.shuffle(expected_trials)
    random.shuffle(violation_trials)
    
    V = len(violation_trials)
    E = len(expected_trials)

    if V == 0:
        return expected_trials[:]

    # Distribute expected trials into V+1 buckets to maximize minimum spacing between violations
    num_buckets = V + 1
    base = E // num_buckets
    remainder = E % num_buckets

    # Create bucket sizes such that early buckets may get +1 until remainder exhausted
    bucket_sizes = [base + (1 if i < remainder else 0) for i in range(num_buckets)]

    buckets = []
    idx = 0
    for size in bucket_sizes:
        bucket = expected_trials[idx:idx+size]
        # small shuffle within each expected bucket
        if len(bucket) > 1:
            random.shuffle(bucket)
        buckets.append(bucket)
        idx += size

    # Interleave: bucket0, violation0, bucket1, violation1, ..., bucketV-1, violationV-1, bucketV
    sequence = []
    for i in range(V):
        sequence.extend(buckets[i])
        sequence.append(violation_trials[i])
    sequence.extend(buckets[-1])  # tail bucket

    # Safety shuffle within non-violation segments without breaking constraints
    sequence = shuffle_within_constraints(sequence)
    
    return sequence

def generate_spacing_pattern(num_violations, num_expected):
    """
    Generate a randomized spacing pattern with 1-5 positions between violations
    """
    if num_violations == 0:
        return []
    
    # Calculate total positions needed (violations + spacing)
    total_positions = num_violations + sum(range(1, 6))  # 1+2+3+4+5 = 15 minimum
    
    # Generate spacing values (1-5) for each violation
    spacing_values = []
    for i in range(num_violations):
        # Use different spacing ranges to create variety
        if i % 3 == 0:
            spacing = random.randint(1, 3)  # Shorter spacing
        elif i % 3 == 1:
            spacing = random.randint(2, 4)  # Medium spacing
        else:
            spacing = random.randint(3, 5)  # Longer spacing
        spacing_values.append(spacing)
    
    # Shuffle the spacing pattern to randomize the order
    random.shuffle(spacing_values)
    
    print(f"Generated spacing pattern: {spacing_values[:10]}..." if len(spacing_values) > 10 else f"Generated spacing pattern: {spacing_values}")
    
    return spacing_values

def shuffle_within_constraints(sequence):
    """
    Shuffle the sequence while maintaining the constraint that no two violations are consecutive
    """
    # Split into segments separated by violations
    segments = []
    current_segment = []
    
    for trial in sequence:
        if trial["trial_type"] in ["early", "late"]:
            if current_segment:
                segments.append(current_segment)
                current_segment = []
            segments.append([trial])  # Violation trials are their own segments
        else:
            current_segment.append(trial)
    
    if current_segment:
        segments.append(current_segment)
    
    # Shuffle within each segment (except single violation segments)
    for i, segment in enumerate(segments):
        if len(segment) > 1 and not any(t["trial_type"] in ["early", "late"] for t in segment):
            random.shuffle(segment)
    
    # Reconstruct sequence
    result = []
    for segment in segments:
        result.extend(segment)
    
    return result

def validate_and_report_sequence(sequence):
    """Validate the final sequence and report statistics"""
    violations = 0
    violation_positions = []
    
    for i in range(1, len(sequence)):
        current_type = sequence[i]["trial_type"]
        prev_type = sequence[i-1]["trial_type"]
        
        if current_type in ["early", "late"] and prev_type in ["early", "late"]:
            violations += 1
            violation_positions.append(i)
    
    print(f"\n=== SEQUENCE VALIDATION ===")
    print(f"Total trials: {len(sequence)}")
    print(f"Violations found: {violations}")
    
    if violations > 0:
        print(f"Violation positions: {violation_positions}")
        print("WARNING: Sequence contains consecutive early/late trials!")
    else:
        print("✓ Sequence is valid - no consecutive early/late trials")
    
    # Count trial types
    expected_count = sum(1 for t in sequence if t["trial_type"] == "expected")
    early_count = sum(1 for t in sequence if t["trial_type"] == "early")
    late_count = sum(1 for t in sequence if t["trial_type"] == "late")
    
    print(f"Trial type distribution:")
    print(f"  Expected: {expected_count} (should be 240)")
    print(f"  Early: {early_count} (should be 30)")
    print(f"  Late: {late_count} (should be 30)")
    
    # Detailed breakdown by onset and lag
    print("\nDetailed breakdown:")
    print("Early violations by onset/lag:")
    for onset in [1500, 1600, 1700]:
        for lag in [1, 3, 6]:
            count = sum(1 for t in sequence if t.get("trial_type") == "early" and t.get("onset") == onset and t.get("lag") == lag)
            print(f"  {onset}ms/Lag{lag}: {count}")
    
    print("Late violations by onset/lag:")
    for onset in [2300, 2400, 2500]:
        for lag in [1, 3, 6]:
            count = sum(1 for t in sequence if t.get("trial_type") == "late" and t.get("onset") == onset and t.get("lag") == lag)
            print(f"  {onset}ms/Lag{lag}: {count}")
    
    print("=" * 30)

def fix_violations_smart(sequence):
    """Smart algorithm to fix consecutive early/late violations by swapping trials"""
    violations = True
    max_fix_attempts = 1000
    fix_attempt = 0
    
    while violations and fix_attempt < max_fix_attempts:
        violations = False
        fix_attempt += 1
        
        for i in range(1, len(sequence)):
            current_type = sequence[i]["trial_type"]
            prev_type = sequence[i-1]["trial_type"]
            
            # If we found a violation, try to fix it
            if current_type in ["early", "late"] and prev_type in ["early", "late"]:
                violations = True
                
                # Try to find a non-violation trial to swap with
                for j in range(len(sequence)):
                    if j != i and j != i-1:  # Don't swap with adjacent trials
                        # Check if swapping would fix the violation
                        if sequence[j]["trial_type"] == "expected":
                            # Try the swap
                            sequence[i], sequence[j] = sequence[j], sequence[i]
                            
                            # Check if this creates new violations
                            new_violations = False
                            for k in range(1, len(sequence)):
                                curr = sequence[k]["trial_type"]
                                prev = sequence[k-1]["trial_type"]
                                if curr in ["early", "late"] and prev in ["early", "late"]:
                                    new_violations = True
                                    break
                            
                            if not new_violations:
                                break  # Good swap, continue
                            else:
                                # Bad swap, revert
                                sequence[i], sequence[j] = sequence[j], sequence[i]
                
                break  # Found a violation, try to fix it
    
    if violations:
        print(f"Warning: Could not completely fix all violations after {max_fix_attempts} attempts")
    else:
        print(f"Successfully fixed all violations after {fix_attempt} attempts")
    
    return sequence

# -----------------------
# Build RSVP stream with adjacency constraints
# -----------------------
def build_stream_with_constraints(T1_pos, T2_pos, T1_val, T2_val):
    # create stream of 30 distractors avoiding adjacent duplicates
    stream = [None]*30
    for i in range(30):
        choice = random.choice(distractors)
        attempt = 0
        while (i>0 and choice == stream[i-1]) and attempt < 20:
            choice = random.choice(distractors)
            attempt += 1
        stream[i] = choice

    # function to attempt to place target safely (tries to adjust neighbors)
    def place_target(pos, val):
        if pos is None or not (0 <= pos < len(stream)):
            return False
        left, right = pos-1, pos+1
        # try to avoid equal neighbors by replacing neighbor if equal to val
        for neighbor in (left, right):
            if 0 <= neighbor < len(stream) and stream[neighbor] == val:
                replaced = False
                for _ in range(20):
                    cand = random.choice(distractors)
                    if cand != val and (neighbor-1 < 0 or cand != stream[neighbor-1]) and (neighbor+1 >= len(stream) or cand != stream[neighbor+1]):
                        stream[neighbor] = cand
                        replaced = True
                        break
                if not replaced:
                    return False
        stream[pos] = val
        # final check no adjacent equal
        if (pos>0 and stream[pos]==stream[pos-1]) or (pos < len(stream)-1 and stream[pos]==stream[pos+1]):
            return False
        return True

    if not place_target(T1_pos, T1_val): return None
    if not place_target(T2_pos, T2_val): return None

    # final scan
    for i in range(1, len(stream)):
        if stream[i] == stream[i-1]:
            return None
    return stream

# -----------------------
# Write all trial details to CSV first
# -----------------------
def create_block_trials():
    """Create trials organized by blocks with exact distribution"""
    all_trials = []
    trial_num = 1
    
    # Training trials (18 total)
    training_trials = []
    for lag in [1,3,6]:
        for _ in range(6):
            T1_val = random.choice(targets)
            T2_val = random.choice(targets)
            while T2_val == T1_val:
                T2_val = random.choice(targets)
            
            trial = {
                "trial_num": trial_num,
                "phase": "training",
                "trial_type": "training", 
                "block": "Training",
                "onset": 2000,
                "lag": lag,
                "T1_val": T1_val,
                "T2_val": T2_val
            }
            training_trials.append(trial)
            all_trials.append(trial)
            trial_num += 1
    
    # Build global pools for violations to match exact onset×lag totals
    early_requirements = {
        (1500,1):3, (1500,3):4, (1500,6):3,
        (1600,1):4, (1600,3):3, (1600,6):3,
        (1700,1):3, (1700,3):3, (1700,6):4,
    }
    late_requirements = {
        (2300,1):3, (2300,3):4, (2300,6):3,
        (2400,1):4, (2400,3):3, (2400,6):3,
        (2500,1):3, (2500,3):3, (2500,6):4,
    }

    early_pool = []
    for (onset, lag), cnt in early_requirements.items():
        for _ in range(cnt):
            early_pool.append((onset, lag))
    late_pool = []
    for (onset, lag), cnt in late_requirements.items():
        for _ in range(cnt):
            late_pool.append((onset, lag))

    # Main trials - 5 blocks of 60 trials each
    for block_num in range(1, 6):
        # Build expected pool for this block (48 trials)
        expected_pool = []
        for lag in [1,3,6]:
            for _ in range(16):
                T1_val = random.choice(targets)
                T2_val = random.choice(targets)
                while T2_val == T1_val:
                    T2_val = random.choice(targets)
                expected_pool.append({
                    "trial_num": None,  # assign after sequencing
                    "phase": "main_expected",
                    "trial_type": "expected",
                    "block": f"Block_{block_num}",
                    "onset": 2000,
                    "lag": lag,
                    "T1_val": T1_val,
                    "T2_val": T2_val
                })

        # Early violations: per block, pick 2 items for each lag from the remaining pool
        early_selected = []
        for lag in [1,3,6]:
            candidates = [(i, item) for i, item in enumerate(early_pool) if item[1] == lag]
            # Shuffle candidates to randomize onset selection
            random.shuffle(candidates)
            if len(candidates) < 2:
                raise AssertionError(f"Not enough early candidates left for lag {lag} in block {block_num}")
            chosen = candidates[:2]
            # Remove chosen from pool by index (remove higher indices first)
            for idx, (onset, lg) in sorted(chosen, key=lambda x: x[0], reverse=True):
                early_pool.pop(idx)
                T1_val = random.choice(targets)
                T2_val = random.choice(targets)
                while T2_val == T1_val:
                    T2_val = random.choice(targets)
                early_selected.append({
                    "trial_num": None,
                    "phase": "main_early",
                    "trial_type": "early",
                    "block": f"Block_{block_num}",
                    "onset": onset,
                    "lag": lg,
                    "T1_val": T1_val,
                    "T2_val": T2_val
                })

        # Late violations: per block, pick 2 items for each lag from the remaining pool
        late_selected = []

        for lag in [1,3,6]:
            candidates = [(i, item) for i, item in enumerate(late_pool) if item[1] == lag]
            random.shuffle(candidates)
            if len(candidates) < 2:
                raise AssertionError(f"Not enough late candidates left for lag {lag} in block {block_num}")
            chosen = candidates[:2]
            for idx, (onset, lg) in sorted(chosen, key=lambda x: x[0], reverse=True):
                late_pool.pop(idx)
                T1_val = random.choice(targets)
                T2_val = random.choice(targets)
                while T2_val == T1_val:
                    T2_val = random.choice(targets)
                late_selected.append({
                    "trial_num": None,
                    "phase": "main_late",
                    "trial_type": "late",
                    "block": f"Block_{block_num}",
                    "onset": onset,
                    "lag": lg,
                    "T1_val": T1_val,
                    "T2_val": T2_val
                })

        # Build violation list (12) and shuffle for variety
        violations = early_selected + late_selected
        random.shuffle(violations)

        # Interleave expected to prevent consecutive violations
        # We need 13 buckets around 12 violations
        bucket_count = len(violations) + 1  # 13
        # Internal buckets must have at least 1 expected to separate violations
        sizes = [0] + [1] * (bucket_count - 2) + [0]  # head, 11 internals (1 each), tail
        remaining = len(expected_pool) - sum(sizes)
        # Distribute remaining randomly across all buckets
        for _ in range(remaining):
            sizes[random.randint(0, bucket_count - 1)] += 1

        # Shuffle expected_pool for randomness
        random.shuffle(expected_pool)
        e_idx = 0
        block_sequence = []
        for i in range(len(violations)):
            # add expected chunk
            for _ in range(sizes[i]):
                trial = expected_pool[e_idx]; e_idx += 1
                trial["trial_num"] = trial_num; trial_num += 1
                block_sequence.append(trial)
            # add one violation
            v = violations[i]
            v["trial_num"] = trial_num; trial_num += 1
            block_sequence.append(v)
        # tail expected
        for _ in range(sizes[-1]):
            trial = expected_pool[e_idx]; e_idx += 1
            trial["trial_num"] = trial_num; trial_num += 1
            block_sequence.append(trial)

        # Append ordered block to all_trials
        all_trials.extend(block_sequence)

    # After allocation, pools should be empty
    assert len(early_pool) == 0, f"Unallocated early violations remain: {len(early_pool)}"
    assert len(late_pool) == 0, f"Unallocated late violations remain: {len(late_pool)}"
    
    # Build main_trials view (exclude training)
    main_trials = [t for t in all_trials if t["phase"] != "training"]
    return training_trials, main_trials, all_trials

def write_all_trial_details(all_trials, writer, fhandle):
    """
    Write all trial details to CSV with empty response- and scoring-related fields.
    The scoring fields include:
    - Response
    - T1_correct
    - T2_correct
    - RT
    - Order       (1 if correct sequence T1 then T2, else 0)
    - T1_seen     (1 if T1 reported anywhere in the response, else 0)
    - T2_seen     (1 if T2 reported anywhere in the response, else 0)
    """
    for trial in all_trials:
        row = [
            participant_name,
            trial["trial_num"],
            trial["phase"],
            trial["trial_type"],
            trial["block"],
            trial["onset"],
            trial["lag"],
            trial["T1_val"],
            trial["T2_val"],
            "",  # Response (empty initially)
            "",  # T1_correct (empty initially)
            "",  # T2_correct (empty initially)
            "",  # RT (empty initially)
            "",  # Order (empty initially)
            "",  # T1_seen (empty initially)
            ""   # T2_seen (empty initially)
        ]
        writer.writerow(row)

    fhandle.flush()
    return len(all_trials)

# -----------------------
# Update CSV row with response data
# -----------------------
def update_csv_row(filename, trial_num, response, T1_correct, T2_correct, RT):
    """Robustly update a specific CSV row (atomic replace, retries)."""
    import io, tempfile
    # Up to 3 attempts in case of transient IO issues
    for _ in range(3):
        # Read all lines in memory
        with open(filename, 'r', newline='', encoding='utf-8') as f_in:
            lines = f_in.readlines()

        # safety: header at index 0, row index equals trial_num
        if trial_num >= len(lines):
            # Nothing to update (should not happen once prewritten). Try again next loop
            continue

        # Parse existing row and pad columns if needed
        reader = csv.reader(io.StringIO(lines[trial_num]))
        try:
            row = next(reader)
        except StopIteration:
            row = []
        # Ensure row has at least 16 columns (0..15) to hold:
        # Response, T1_correct, T2_correct, RT, Order, T1_seen, T2_seen
        while len(row) < 16:
            row.append("")

        # Update response fields (indices adjusted for Block number column)
        row[9] = response
        row[10] = T1_correct
        row[11] = T2_correct
        row[12] = RT

        # Derive additional scoring columns based on the response:
        # - Order: 1 if correct sequence (both T1 and T2 correct), else 0
        # - T1_seen: 1 if T1_val appears anywhere in the response, else 0
        # - T2_seen: 1 if T2_val appears anywhere in the response, else 0
        t1_val = str(row[7]) if row[7] is not None else ""
        t2_val = str(row[8]) if row[8] is not None else ""
        resp_str = str(response or "")

        try:
            t1_corr_num = int(T1_correct)
        except (TypeError, ValueError):
            t1_corr_num = 0
        try:
            t2_corr_num = int(T2_correct)
        except (TypeError, ValueError):
            t2_corr_num = 0

        order = 1 if (t1_corr_num == 1 and t2_corr_num == 1) else 0
        t1_seen = 1 if (t1_val and t1_val in resp_str) else 0
        t2_seen = 1 if (t2_val and t2_val in resp_str) else 0

        row[13] = str(order)
        row[14] = str(t1_seen)
        row[15] = str(t2_seen)

        # Replace in-memory line with serialized CSV
        output = io.StringIO()
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(row)
        lines[trial_num] = output.getvalue()

        # Write to temp file then atomically replace original
        dir_name = os.path.dirname(filename) or '.'
        with tempfile.NamedTemporaryFile('w', delete=False, dir=dir_name, newline='', encoding='utf-8') as f_tmp:
            f_tmp.writelines(lines)
            f_tmp.flush()
            os.fsync(f_tmp.fileno())
            tmp_name = f_tmp.name

        # Atomic replace
        os.replace(tmp_name, filename)
        return

# -----------------------
# Firebase upload helpers
# -----------------------
FIREBASE_RTDB_URL = "https://tanaya-thesis-default-rtdb.asia-southeast1.firebasedatabase.app/"  # TODO: replace with your RTDB URL
FIREBASE_AUTH_TOKEN = "Z8m7LespGhLCcUbEQLEtbwXoBYVHjbsDs3FtuPso"       # TODO: replace with your token/secret
LOCAL_QUEUE_FILE = "firebase_upload_queue.jsonl"

def _queue_local(payload: dict):
    try:
        with open(LOCAL_QUEUE_FILE, "a", encoding="utf-8") as qf:
            qf.write(json.dumps(payload) + "\n")
    except Exception:
        pass

def upload_result_to_firebase(participant: str, trial_num: int, payload: dict, timeout_s: float = 2.0, retries: int = 2):
    """
    Synchronously upload a per-trial JSON payload to Firebase Realtime Database via REST.
    Falls back to a local queue on failure. Blocks (short) before next trial.
    """
    if not FIREBASE_RTDB_URL:
        _queue_local({"participant": participant, "trial_num": trial_num, "data": payload, "ts": time.time()})
        return
    url = f"{FIREBASE_RTDB_URL.rstrip('/')}/results/{participant}/{trial_num}.json"
    params = {}
    if FIREBASE_AUTH_TOKEN:
        params["auth"] = FIREBASE_AUTH_TOKEN
    data = json.dumps(payload)
    for attempt in range(retries + 1):
        try:
            # No timeout by request; this runs in a background thread when using the async wrapper
            resp = requests.put(url, params=params, data=data, headers={"Content-Type": "application/json"})
            if 200 <= resp.status_code < 300:
                return
        except Exception:
            pass
        time.sleep(0.2)
    # If we reach here, enqueue locally
    _queue_local({"participant": participant, "trial_num": trial_num, "data": payload, "ts": time.time()})

def flush_local_queue(timeout_s: float = 2.0):
    """
    Try to replay queued uploads at start/end of the experiment.
    """
    if not os.path.exists(LOCAL_QUEUE_FILE) or not FIREBASE_RTDB_URL:
        return
    try:
        # Read all queued lines
        with open(LOCAL_QUEUE_FILE, "r", encoding="utf-8") as qf:
            lines = qf.readlines()
    except Exception:
        return
    if not lines:
        return
    remaining = []
    for line in lines:
        try:
            item = json.loads(line)
        except Exception:
            continue
        participant = item.get("participant")
        trial_num = item.get("trial_num")
        data = item.get("data")
        if not participant or trial_num is None or not isinstance(data, dict):
            continue
        try:
            upload_result_to_firebase(participant, trial_num, data, timeout_s=None, retries=1)
        except Exception:
            remaining.append(line)
    # Rewrite queue with any remaining lines
    try:
        with open(LOCAL_QUEUE_FILE, "w", encoding="utf-8") as qf:
            for r in remaining:
                qf.write(r)
    except Exception:
        pass

def upload_result_to_firebase_async(participant: str, trial_num: int, payload: dict):
    """
    Fire-and-forget uploader; spawns a daemon thread so trial flow is never blocked.
    """
    import threading
    def _runner():
        try:
            upload_result_to_firebase(participant, trial_num, payload, timeout_s=None, retries=2)
        except Exception:
            _queue_local({"participant": participant, "trial_num": trial_num, "data": payload, "ts": time.time()})
    t = threading.Thread(target=_runner, daemon=True)
    t.start()

# -----------------------
# Run a single trial (updates CSV row)
# -----------------------
def run_trial(trial, trial_num, filename):
    # Pre-trial fixation
    fixation.draw(); win.flip(); core.wait(0.5)

    # compute positions (ensure T2 fits by shifting left if needed while preserving lag)
    T1_pos = trial["onset"] // 100
    T1_pos = min(max(T1_pos,0),29)
    lag = trial["lag"]
    T2_pos = T1_pos + lag if lag is not None else None
    if T2_pos is not None and T2_pos > 29:
        # shift both T1 and T2 left so that T2 lands at the last index (29)
        shift = T2_pos - 29
        T1_pos = max(0, T1_pos - shift)
        T2_pos = T1_pos + lag

    # build stream (retry attempts). Use pre-assigned targets from trial
    attempts, stream = 0, None
    while attempts < 50 and stream is None:
        T1_val = trial.get("T1_val", random.choice(targets))
        T2_val = trial.get("T2_val", random.choice(targets))
        # avoid identical adjacent when lag==1
        if T2_pos is not None and abs(T2_pos - T1_pos) == 1 and T1_val == T2_val:
            attempts += 1
            continue
        stream = build_stream_with_constraints(T1_pos, T2_pos, T1_val, T2_val)
        attempts += 1

    # fallback naive stream
    if stream is None:
        stream = [random.choice(distractors) for _ in range(30)]
        for i in range(1,30):
            if stream[i] == stream[i-1]:
                for _ in range(20):
                    cand = random.choice(distractors)
                    if cand != stream[i-1]:
                        stream[i] = cand
                        break
        # Place the pre-assigned targets to keep CSV and display consistent
        if 0 <= T1_pos < 30:
            stream[T1_pos] = trial.get("T1_val", random.choice(targets))
        if T2_pos is not None and 0 <= T2_pos < 30:
            stream[T2_pos] = trial.get("T2_val", random.choice(targets))

    # Present RSVP with precise beep at 1850 ms after stream start
    trialClock = core.Clock()
    beep_played = False
    for idx in range(30):
        scheduled = idx * 0.1  # seconds
        # wait until scheduled, checking for beep
        while trialClock.getTime() < scheduled:
            if not beep_played and trialClock.getTime() >= 1.85:
                beep.play(); beep_played = True
            core.wait(0.001)
        # show item for 100 ms (but still check beep during display)
        stimulus.text = stream[idx]; stimulus.draw(); win.flip()
        display_end = scheduled + 0.1
        while trialClock.getTime() < display_end:
            if not beep_played and trialClock.getTime() >= 1.85:
                beep.play(); beep_played = True
            core.wait(0.001)

    # final safety: play beep if not played yet and time passed
    if not beep_played and trialClock.getTime() >= 1.85:
        beep.play(); beep_played = True

    # collect response (typed up to two digits from targets)
    response_keys = []
    rt_clock = core.Clock()
    while True:
        instr.draw()
        response_display.text = ''.join(response_keys)
        response_display.draw()
        win.flip()

        keys = event.getKeys(timeStamped=rt_clock)
        enter_time = None
        # Process non-submit keys first
        for key, t in keys:
            if key == 'escape':
                win.close(); core.quit()
            elif key == 'backspace':
                if response_keys:
                    response_keys.pop()
            elif key == 'return':
                enter_time = t if enter_time is None else enter_time
            else:
                # Accept any digit 0-9 for response entry (not only targets)
                if len(key) == 1 and key.isdigit() and len(response_keys) < 2:
                    response_keys.append(key)

        # Submit once after processing keys in this batch
        if enter_time is not None:
            response = ''.join(response_keys)[:2]

            # Compute ground truth targets from the shown stream
            shown_T1 = stream[T1_pos] if 0 <= T1_pos < len(stream) else None
            shown_T2 = stream[T2_pos] if (T2_pos is not None and 0 <= T2_pos < len(stream)) else None

            # Compute correctness robustly
            has_first = len(response) >= 1
            has_second = len(response) >= 2 and shown_T2 is not None

            T1_correct = 1 if (shown_T1 is not None and has_first and response[0] == shown_T1) else 0
            T2_correct = 1 if (shown_T2 is not None and has_second and response[1] == shown_T2) else 0

            RT = round(enter_time, 3) if enter_time is not None else None

            # Show feedback
            if T1_correct == 1 and T2_correct == 1:
                feedback_display.text = "Correct!"
                feedback_display.color = "green"
            else:
                feedback_display.text = "Incorrect"
                feedback_display.color = "red"
            
            # Display feedback for 1 second
            instr.draw()
            response_display.text = response
            response_display.draw()
            feedback_display.draw()
            win.flip()
            core.wait(1.0)

            # Update the CSV row with response data
            update_csv_row(filename, trial_num, response, T1_correct, T2_correct, RT)
            # Also upload to Firebase asynchronously (non-blocking)
            try:
                firebase_payload = {
                    "participant": participant_name,
                    "trial_num": trial_num,
                    "phase": trial.get("phase"),
                    "trial_type": trial.get("trial_type"),
                    "block": trial.get("block"),
                    "t1_onset_ms": trial.get("onset"),
                    "lag": trial.get("lag"),
                    "t1_val": stream[T1_pos] if 0 <= T1_pos < len(stream) else None,
                    "t2_val": stream[T2_pos] if (T2_pos is not None and 0 <= T2_pos < len(stream)) else None,
                    "response": response,
                    "t1_correct": T1_correct,
                    "t2_correct": T2_correct,
                    "rt": RT,
                    "timestamp": datetime.datetime.now().isoformat(timespec="seconds")
                }
                upload_result_to_firebase_async(participant_name, trial_num, firebase_payload)
            except Exception:
                pass
            return

# -----------------------
# Prepare CSV file
# -----------------------
timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
safe_name = "".join(c for c in participant_name if c.isalnum() or c in (" ", "_")).strip()
if not safe_name:
    safe_name = "participant"
filename = f"RSVP_results_{safe_name}_{timestamp}.csv"
i = 1
basefn = filename
while os.path.exists(filename):
    filename = basefn.replace(".csv", f"_{i}.csv")
    i += 1

# Write CSV headers
f = open(filename, "w", newline="")
writer = csv.writer(f)
writer.writerow([
    "Participant name", "Trial number", "Phase", "Trial type", "Block number", "T1 onset (ms)", "Lag",
    "T1_val", "T2_val",
    "Response", "T1_correct", "T2_correct", "RT",
    "Order", "T1_seen", "T2_seen"
])
f.flush()

# -----------------------
# Run experiment: training first, then main
# -----------------------
training_trials, main_trials, all_trials = create_block_trials()
assert len(training_trials) == 18, f"Training count mismatch: {len(training_trials)}"
assert len(main_trials) == 300, f"Main count mismatch: {len(main_trials)}"  # 5 blocks × 60 trials
assert len(all_trials) == 318, f"Total count mismatch: {len(all_trials)}"  # 18 training + 300 main

# Write all trial details to CSV first
total_trials = write_all_trial_details(all_trials, writer, f)
print(f"Written {total_trials} trial details to CSV")

# Close the prewrite handle before per-trial updates to avoid Windows file locks
try:
    f.close()
except Exception:
    pass

# (Optional) You can flush the local queue here if desired
# Run training trials (Screens 1-4 shown already)
for trial in training_trials:
    run_trial(trial, trial["trial_num"], filename)

# After practice, show Screen 5 (Main-phase instructions)
show_text_screen(main_start_txt)

# Run main trials in 5 blocks (60 each)
for block_num in range(1, 6):
    block_trials = [t for t in main_trials if t["block"] == f"Block_{block_num}"]
    assert len(block_trials) == 60, f"Block {block_num} has {len(block_trials)} trials, should be 60"

    for trial in block_trials:
        run_trial(trial, trial["trial_num"], filename)

    # Show Screen 6 in the breaks (not after last block)
    if block_num < 5:
        show_text_screen(break_txt)

# Show Screen 7 (end of experiment)
show_text_screen(end_txt)

# -----------------------
# Close and quit
# -----------------------
win.close()
core.quit()
