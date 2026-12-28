"""Generate the original ambience and foley used by SproutHarbor."""

from array import array
from math import exp, pi, sin, sqrt
from pathlib import Path
import random
import sys
import wave


RATE = 24000
OUTPUT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/HarborSounds"


def step(kind, variant):
    rng = random.Random(100 * kind + variant)
    duration = (.21, .18, .22, .22)[kind]
    base_pitch = (72, 63, 57, 79)[kind] + rng.uniform(-7, 7)
    grain_count = (17, 13, 33, 22)[kind]
    grains = [(rng.uniform(.012, duration * .78), rng.uniform(.0014, .009), rng.uniform(.15, .7))
              for _ in range(grain_count)]
    low, smooth, last = 0.0, 0.0, 0.0
    for index in range(int(RATE * duration)):
        t = index / RATE
        noise = rng.uniform(-1, 1)
        low += .056 * (noise - low)
        smooth += .39 * (noise - smooth)
        brush = smooth - low
        tick = noise - last
        last = noise
        attack = min(1.0, t / .011)
        heel = exp(-t * 32) * sin(2 * pi * (base_pitch * t - t * t * 36))
        texture = sum(power * exp(-((t - start) / spread) ** 2) for start, spread, power in grains)
        if kind == 0:  # Leaves and grass compress under the boot.
            voice = .57 * heel + texture * (.22 * brush + .018 * tick)
        elif kind == 1:  # Short, low earth contact with a little loose grit.
            voice = .64 * heel + texture * (.20 * low + .13 * brush)
        elif kind == 2:
            crust = exp(-t * 19) * exp(-((t - .027) / .024) ** 2)
            voice = .37 * heel + texture * (.29 * brush + .13 * tick) + .23 * crust * noise
        else:
            drops = sin(2 * pi * (420 * t + 3150 * t * t)) * exp(-t * 29)
            voice = .35 * heel + .22 * drops + texture * (.25 * brush + .045 * tick)
        yield attack * max(0.0, 1.0 - (t / duration) ** 3) * voice


def action(kind, variant):
    rng = random.Random(930 + 100 * kind + variant)
    duration = (.48, .33, .38, .19)[kind]
    # Randomized droplets, seed/pod fibres, and two offset metal contacts.
    droplets = [(rng.uniform(.02, .41), rng.uniform(470, 1550), rng.uniform(.12, .40))
                for _ in range(28)]
    palette = (770.0 + variant * 31, 1070.0 + variant * 42)
    low, mid = 0.0, 0.0
    for index in range(int(RATE * duration)):
        t = index / RATE
        noise = rng.uniform(-1, 1)
        low += .07 * (noise - low)
        mid += .48 * (noise - mid)
        edge = mid - low
        if kind == 0:
            flow = sin(pi * min(.999, t / duration)) ** 1.5
            drops = 0
            for start, tone, gain in droplets:
                dt = t - start
                if 0 <= dt < .063:
                    drops += gain * min(1.0, dt * 980) * exp(-dt * 88) * sin(2 * pi * (tone * dt - 820 * dt * dt))
            voice = .22 * drops + .79 * flow * edge + .30 * flow * low
        elif kind == 1:
            fibre = edge * exp(-((t - .029) / .021) ** 2)
            dt = max(0.0, t - .038)
            hollow = (sin(2 * pi * palette[0] * dt) + .26 * sin(2 * pi * palette[0] * 1.47 * dt))
            voice = .31 * fibre + .38 * min(1.0, dt * 140) * exp(-dt * 19) * hollow
            voice += .13 * sin(2 * pi * 145 * t) * exp(-t * 31)
        elif kind == 2:
            voice = .08 * exp(-t * 63) * edge
            for contact, tone in ((0.0, palette[0] * 1.41), (.074, palette[1] * 1.29)):
                dt = t - contact
                if dt <= 0:
                    continue
                metal = .55 * sin(2 * pi * tone * dt) * exp(-dt * 18)
                metal += .20 * sin(2 * pi * tone * 1.81 * dt) * exp(-dt * 57)
                metal += .11 * sin(2 * pi * tone * 2.78 * dt) * exp(-dt * 68)
                voice += metal * min(1.0, dt * 420)
        else:
            knock = sin(2 * pi * (96 * t - t * t * 87)) * exp(-t * 37)
            voice = .43 * knock + .64 * (low + .35 * edge) * exp(-t * 20)
        yield min(1.0, t * 260) * max(0.0, 1.0 - (t / duration) ** 4) * voice


def wood_contact(kind, variant):
    """Short hardwood resonances for steps, the latch and putting furniture down."""
    rng = random.Random(2500 + kind * 37 + variant)
    contacts = (
        ((0.0, 144, .65), (.031, 200, .44)),
        ((0.0, 322, .37), (.094, 238, .44), (.137, 482, .27)),
        ((0.0, 120, .79), (.028, 164, .31)),
    )[kind]
    duration = (.176, .245, .166)[kind]
    pitch = rng.uniform(.92, 1.08)
    filtered = 0.0
    for index in range(int(RATE * duration)):
        t = index / RATE
        noise = rng.uniform(-1, 1)
        filtered += .38 * (noise - filtered)
        voice = 0.0
        for at, tone, gain in contacts:
            dt = t - at
            if dt < 0:
                continue
            phase = 2 * pi * tone * pitch * dt
            modes = exp(-dt * 41) * sin(phase) + .28 * exp(-dt * 67) * sin(2.14 * phase)
            impact = .29 * (noise - filtered) * exp(-dt * 118)
            voice += gain * min(1, dt * 660) * (modes + impact)
        yield max(0.0, 1.0 - (t / duration) ** 5) * voice


def write(name, samples, target_rms=None):
    values = list(samples)
    peak = max(abs(v) for v in values)
    rms = sqrt(sum(x * x for x in values) / len(values))
    headroom = .73 / max(.25, peak)
    if target_rms is not None:
        headroom = min(.73 / peak, target_rms / rms)
    pcm = array("h", (round(max(-1, min(1, v * headroom)) * 32767) for v in values))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(str(OUTPUT / (name + ".wav")), "wb") as clip:
        clip.setparams((1, 2, RATE, len(pcm), "NONE", "not compressed"))
        clip.writeframes(pcm.tobytes())
    print(f"SPROUT_FOLEY {name} samples={len(pcm)} rms={rms * headroom:.3f}")


def cabin_sounds():
    for cue, name in enumerate(("step-wood", "door", "furniture")):
        for variant in range(1, 4 if cue == 0 else 3):
            write(f"{name}-{variant}", wood_contact(cue, variant))


def insect_sounds():
    def net_swing(seed):
        rng = random.Random(seed)
        low = mid = 0.0
        for i in range(int(RATE * .19)):
            t = i / RATE
            noise = rng.uniform(-1, 1)
            low += .065 * (noise - low)
            mid += .36 * (noise - mid)
            envelope = exp(-((t - .072) / .036)**2) * min(1, t * 82)
            yield (mid - low) * envelope

    def field_note():
        for i in range(int(RATE * .31)):
            t = i / RATE
            value = 0.0
            for delay, pitch in ((0, 556), (.072, 741)):
                elapsed = t - delay
                if elapsed >= 0:
                    value += min(1, elapsed * 430) * exp(-elapsed * 18) * (
                        sin(2 * pi * pitch * elapsed) + .21 * sin(4.02 * pi * pitch * elapsed))
            yield value

    for variant in (1, 2):
        write(f"net-swish-{variant}", net_swing(914 + variant))
    write("insect-seen-1", field_note())



def band_noise(length, seed, low_hz, high_hz):
    """Band-limited noise with the filter primed from the end of the loop."""
    rng = random.Random(seed)
    noise = [rng.uniform(-1, 1) for _ in range(length)]
    low_blend = 1 - exp(-2 * pi * low_hz / RATE)
    high_blend = 1 - exp(-2 * pi * high_hz / RATE)
    slow = fast = 0.0
    for index in range(-min(length, RATE // 4), length):
        value = noise[index]
        slow += low_blend * (value - slow)
        fast += high_blend * (value - fast)
        if index >= 0:
            yield fast - slow


def add_event(samples, start, duration, voice):
    offset = round(start * RATE)
    for index in range(round(duration * RATE)):
        samples[(offset + index) % len(samples)] += voice(index / RATE)


def bubble(pitch, fall, decay):
    def voice(t):
        phase = 2 * pi * (pitch * t - fall * t * t)
        ring = sin(phase) + .22 * sin(1.78 * phase)
        return min(1, t * 440) * exp(-t * decay) * ring
    return voice


def river_shallows():
    seconds = 9.37
    length = round(seconds * RATE)
    surface = band_noise(length, 470, 200, 3100)
    deeper = band_noise(length, 471, 76, 470)
    samples = [
        (.67 + .21 * sin(2 * pi * i * 3 / length)) * surface_noise + .45 * deep_noise
        for i, (surface_noise, deep_noise) in enumerate(zip(surface, deeper))
    ]
    rng = random.Random(472)
    for _ in range(86):
        start = rng.uniform(0, seconds)
        ring = bubble(rng.uniform(290, 1220), rng.uniform(280, 1100), rng.uniform(43, 85))
        gain = rng.uniform(.009, .056)
        add_event(samples, start, .105, lambda t: gain * ring(t))
    return samples


def meadow_rain():
    seconds = 9.78
    length = round(seconds * RATE)
    patter = band_noise(length, 873, 830, 6000)
    canopy = band_noise(length, 874, 115, 1400)
    samples = [
        (.59 + .09 * sin(2 * pi * i * 3 / length)) * fine + .46 * broad
        for i, (fine, broad) in enumerate(zip(patter, canopy))
    ]
    rng = random.Random(875)
    for _ in range(182):
        start = rng.uniform(0, seconds)
        ring = bubble(rng.uniform(650, 2300), rng.uniform(900, 2300), rng.uniform(87, 150))
        gain = rng.uniform(.012, .105)
        add_event(samples, start, .060, lambda t: gain * ring(t))
    return samples


def grove_day():
    seconds = 11.06
    length = round(seconds * RATE)
    foliage = band_noise(length, 431, 160, 1850)
    samples = [.37 * (1 + .29 * sin(2 * pi * i * 3 / length)) * value
               for i, value in enumerate(foliage)]

    def chirp(start, duration, pitch, bend, gain):
        def voice(t):
            progress = t / duration
            phase = 2 * pi * (pitch * t + bend * t * progress * .5) + .55 * sin(2 * pi * 24 * t)
            throat = sin(phase) + .21 * sin(2.02 * phase)
            return gain * sin(pi * progress) ** 1.8 * throat
        add_event(samples, start, duration, voice)

    for at, duration, pitch, bend, gain in (
        (.36, .14, 1730, 690, .13), (.54, .17, 2190, -400, .095),
        (2.41, .22, 1580, -720, .15), (2.69, .13, 1600, 590, .075),
        (5.08, .10, 2450, -430, .083), (5.21, .16, 2310, -660, .13), (5.49, .16, 1660, 410, .07),
        (8.15, .24, 1400, -350, .077), (8.57, .15, 1890, 370, .09),
        (10.36, .13, 1820, 420, .071), (10.61, .19, 2180, -735, .065)
    ):
        chirp(at, duration, pitch, bend, gain)
    return samples


def reeds_at_night():
    seconds = 10.13
    length = round(seconds * RATE)
    leaves = band_noise(length, 824, 110, 1380)
    samples = [.29 * (1 + .2 * sin(2 * pi * i * 2 / length)) * value
               for i, value in enumerate(leaves)]

    def call(start, duration, pitch, rhythm, gain):
        def voice(t):
            wing = max(0, sin(2 * pi * rhythm * t)) ** 2
            vibration = sin(2 * pi * pitch * t) + .24 * sin(2 * pi * (pitch + 93) * t)
            return gain * sin(pi * t / duration) ** 1.4 * wing * vibration
        add_event(samples, start, duration, voice)

    for at, pitch, rhythm in (
        (.25, 3480, 23), (2.15, 2930, 29), (4.56, 3580, 24), (7.62, 3090, 27), (9.05, 3450, 25)
    ):
        call(at, .23, pitch, rhythm, .13)
        call(at + .32, .27, pitch - 70, rhythm, .084)
        call(at + .70, .19, pitch + 30, rhythm, .046)
    return samples


def fishing_sounds():
    rng = random.Random(307)

    def plop(name, duration, impacts):
        length = round(duration * RATE)
        samples = [.40 * noise * exp(-index / (RATE * .035)) * min(1, index / (.002 * RATE))
                   for index, noise in enumerate(band_noise(length, rng.randrange(10000), 280, 3600))]
        for at, pitch, fall, decay, gain in impacts:
            ring = bubble(pitch, fall, decay)
            add_event(samples, at, min(.12, duration - at), lambda t: gain * ring(t))
        write(name, samples)

    plop("float-splash-1", .195, ((0, 430, 980, 45, .27), (.029, 1090, 2660, 88, .18)))
    plop("float-splash-2", .210, ((0, 365, 890, 48, .25), (.043, 920, 1700, 82, .20)))
    plop("fish-bite-1", .233, ((0, 550, 880, 34, .48), (.064, 888, 2000, 44, .39)))

    samples = [0.0] * round(RATE * .365)
    for at, pitch, gain in ((0, 590, .43), (.072, 886, .51)):
        def tone(t):
            phase = 2 * pi * pitch * t
            return gain * min(1, t * 290) * exp(-t * 16) * (sin(phase) + .19 * sin(2 * phase))
        add_event(samples, at, min(.28, .365 - at), tone)
    write("fish-landed-1", samples)


def soundscape():
    write("river-shallows", river_shallows(), target_rms=.15)
    write("rain-meadow", meadow_rain(), target_rms=.14)
    write("day-grove", grove_day(), target_rms=.104)
    write("night-reeds", reeds_at_night(), target_rms=.087)
    fishing_sounds()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for cue, name in enumerate(("grass", "soil", "snow", "puddle")):
        for variant in range(1, 4 if cue != 3 else 3):
            write(f"step-{name}-{variant}", step(cue, variant))
    for cue, name in enumerate(("water", "harvest", "coins", "hoe")):
        for variant in (1, 2):
            write(f"{name}-{variant}", action(cue, variant))


if __name__ == "__main__":
    if sys.argv[1:] == ["cabin"]:
        cabin_sounds()
    elif sys.argv[1:] == ["insects"]:
        insect_sounds()
    elif sys.argv[1:] == ["soundscape"]:
        soundscape()
    else:
        main()
        cabin_sounds()
        insect_sounds()
        soundscape()
