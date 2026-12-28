"""Word tables. Everything is generic: no product, company or character names."""
ADJECTIVES = """nervous retired clockwork moss-covered sleepless polite exiled magnetic
half-finished moonlit stubborn borrowed hollow overcharged forgetful tiny""".split()
ROLES = """lamplighter beekeeper locksmith cartographer ferry-pilot bell-ringer
lighthouse-robot mushroom-knight tide-witch signal-operator junk-golem comet-courier
clockmaker well-digger puppet-thief weather-engineer""".split()
ABILITIES = [
    "swaps places with their own shadow", "freezes one row of the screen",
    "walks on any surface they have lit", "folds into a wheel to roll through gaps",
    "stores one sound and replays it as a weapon", "grows heavier with every item carried",
    "rewinds only the enemies", "builds bridges out of falling objects",
    "borrows the movement of the last enemy defeated", "digs holes that slowly close",
    "changes gravity on every landing", "turns invisible while standing still"]
FLAWS = ["cannot stop quickly", "is afraid of the dark", "loses colour when hurt",
         "can only turn left in the air", "wakes everything when running",
         "forgets one ability at each door", "must never touch water", "owes the villain a favour"]
PLACES = ["a city inside a stopped clock", "a drowned railway", "an orchard on a small moon",
          "a library that rearranges itself", "a frozen radio station", "a volcano run as a bakery",
          "the inside of a sleeping machine", "a desert of broken mirrors",
          "a carnival after closing time", "a lighthouse above the clouds"]
WANTS = ["repair the last working star", "return a stolen melody", "deliver a letter before dawn",
         "free the workers from an endless shift", "find who switched off the colours",
         "bring a lost sibling home", "stop the tide from rising", "win back their own name"]
OPPONENTS = ["a collector who keeps moments in jars", "a former friend with the same ability",
             "a machine obeying an outdated order", "a king who has outlawed silence",
             "a swarm that copies every move", "a judge who changes the rules at each level",
             "the hero's own future self", "a gardener whose plants eat light"]
TWISTS = ["the opponent is right about the danger", "each victory makes the home town darker",
          "the map is a portrait of the opponent", "the guide has been dead since the first level",
          "the final door opens only if an ability is given up", "the enemies are trying to escape too",
          "the goal was at the starting point", "saving everyone needs the opponent's help"]

# (what is seen, what it tells the player)
VISUALS = [
    ("defeated enemies burst into square particles", "impact"),
    ("enemies assemble out of scattered pixels", "warning"),
    ("a struck enemy flashes white for two frames", "impact"),
    ("the picture freezes briefly on a heavy blow", "weight"),
    ("the whole screen shakes and settles", "weight"),
    ("a shadow shrinks as the hero jumps higher", "height"),
    ("three background layers scroll at different speeds", "depth"),
    ("road stripes alternate and rush closer", "speed"),
    ("expanding rectangles form a tunnel", "speed"),
    ("star points stretch into streaks", "speed"),
    ("a chequered plane slides to the horizon", "depth"),
    ("distant hills fade towards the sky colour", "depth"),
    ("palette steps carry day into night", "time"),
    ("the hero's lamp reveals only a small circle", "danger"),
    ("only a pair of eyes shows in the dark", "danger"),
    ("lightning reveals the room for an instant", "danger"),
    ("colour returns to a grey world area by area", "progress"),
    ("dug holes slowly fill in again", "time"),
    ("a tower rotates while the hero stays centred", "depth"),
    ("a huge opponent is drawn from background tiles", "scale"),
    ("letters ride a sine wave along the bottom", "celebration"),
    ("horizontal colour bars glide behind the title", "celebration"),
    ("cycling colours make still water flow", "life"),
    ("a circle closes on the hero at the end", "ending"),
    ("carried treasure scatters when the hero is hit", "loss"),
    ("a boss breaks apart in many small explosions", "victory"),
    ("shelter erodes pixel by pixel", "pressure"),
    ("the hero changes shape through a flickering silhouette", "transformation")]
SOUNDS = [
    ("a four-note bass march that speeds up as enemies thin out", "pressure"),
    ("a two-tone pulse like a heartbeat", "danger"),
    ("a short rising arpeggio for a collected item", "reward"),
    ("two quick high notes, the second held", "reward"),
    ("a falling pitch sweep that wilts at the end", "loss"),
    ("a fast downward sweep for a shot", "impact"),
    ("decaying low noise for an explosion", "impact"),
    ("an upward sweep whose length follows the jump", "height"),
    ("music that plays only while the hero moves", "life"),
    ("the theme restarting faster when time is short", "pressure"),
    ("a coarse, robotic taunt from the opponent", "danger"),
    ("a secret signalled by a chromatic run", "discovery"),
    ("rapid ticks while energy refills", "reward"),
    ("one long explosion, then complete silence", "ending"),
    ("an echo made by repeating the lead quietly on a second channel", "depth"),
    ("rapid ticks for text appearing letter by letter", "life")]

# name: (scale in semitones, slowest and fastest beat in Hz, progressions as scale degrees, advice)
MOODS = {
    "heroic": ((0, 2, 4, 5, 7, 9, 11), (2.2, 2.8), ((0, 4, 5, 3), (0, 3, 4, 0)),
               "lead with wide upward leaps, answer with steps downward"),
    "ominous": ((0, 1, 3, 5, 7, 8, 10), (2.0, 2.4), ((0, 1, 0, 6), (0, 5, 1, 0)),
                "hold the bass still and let the flat second rub against it"),
    "melancholic": ((0, 2, 3, 5, 7, 8, 10), (2.0, 2.3), ((0, 5, 2, 6), (0, 3, 5, 4)),
                    "add slow vibrato only on notes longer than one beat"),
    "mischievous": ((0, 2, 3, 5, 7, 9, 10), (2.3, 2.9), ((0, 3, 0, 6), (0, 6, 3, 0)),
                    "leave holes in the lead for the percussion to answer"),
    "dreamlike": ((0, 2, 4, 6, 7, 9, 11), (2.0, 2.3), ((0, 1, 0, 4), (0, 1, 4, 0)),
                  "sweep the pulse width slowly and echo the lead"),
    "frantic": ((0, 2, 3, 5, 7, 8, 11), (2.7, 3.0), ((0, 3, 4, 0), (0, 5, 3, 4)),
                "double the bass rhythm and shorten every lead note")}
DUTIES = (0.125, 0.25, 0.5)
