# avara

**Ambient Video, Articulated with Responsive Audio**

![Eleven points of light, each with a name, joined by glowing lines](docs/banner.png)

> *avara* (Finnish): wide, open, spacious.
> Said of a landscape, of a sky, of a mind.

Give avara a text. It gives back a few minutes of quiet: a voice that tells, lights that move through the dark, and music that knows when to
hold its breath.

## Every world is a light in a larger one

![Four moments of one zoom: a cloud of dots shrinks to a light at the root of a tree](docs/zoom.png)

There are no cuts. When a thought is finished, the camera draws back, and the whole world it was in becomes one small light at the root of the
next. Or it falls into a light, and finds that somebody has been living there all along.

![Six scenes: a globe, a robot arm and a cup, a mosaic, a spiral of memories, a network, a stack of curves](docs/scenes.png)

No image model dreams these pictures. Programs draw them, line by line, from nothing but the time.

## The music listens

It knows every word before the first note is played, and it has manners.

Before the voice begins, the players let their notes fade and start few new ones. While the voice speaks, they stay out of its way.
When it pauses, somebody may step forward with a small solo, and be done before the next word.

When the camera draws back, the music climbs an octave and lands on a wide, open chord. When the camera dives, the music sinks, brightens, and
comes to rest in a consonance. And once in every film there is a silence, and after it everybody plays.

## Every light is a note

How high it hangs is its pitch. Where it stands is where you hear it. Its color is the instrument.

| Light | plucked, struck or short | held |
|---|---|---|
| red | pizzicato | cello |
| orange | marimba | clarinet |
| yellow | harp | horn |
| green | staccato flute | flute |
| blue | celesta, with a shimmer | choir |
| violet | music box | oboe |
| white | glockenspiel | strings |

A light that appears all at once is a struck note, and its flash falls on whatever is behind it. A light that fades in is a grain of sound with no
beginning you could point at. A light that travels is a note held for as long as the journey lasts, and when it turns, the melody turns.

## The subject chooses its colors

![The same three scenes five times: dark and technical, light and fresh, loud yellow, a child's paint box, quiet linen](docs/looks.png)

Science glows in the dark. A garden gets daylight. A joke may be as cheesy as it likes, a children's film opens the whole paint box, and a fine
dinner is served on quiet linen. The letters follow the colors, and the colors are heard, too.

If you have a taste of your own, avara keeps to it: for one film, for a series, or for everything you make.

## Make one

```bash
./make_video.sh samples/ai-11-problems.txt ai-11-problems --mood "curious and clear-eyed" --draft
```

Leave out `--draft` for the full picture, 1080p at 30 frames per second. The film, with subtitles, will be in `films/ai-11-problems/`, and beside
it `story.json`: every sentence, picture and pause, waiting for your pencil. Change a line, run the command again, and the film
changes with it. Do read what the language model wrote. It tells well, but it can be wrong.

## From a page of text to a film

The film in these pictures began as [`samples/ai-11-problems.txt`](samples/ai-11-problems.txt): a dense page of headings and bullets about what AI cannot do yet.
This is the way it went.

1. **A story is written.** A language model turns the list into speech: short sentences, a picture for each idea, a pause where a thought turns, and a
   mood that rises and falls. This is [`ai-11-problems-story.json`](examples/ai-11-problems/ai-11-problems-story.json), and it is the only step where an AI writes. For this film it was Claude.
   (The pictures here were made from [the same story with its creator's own colors](films/ai-11-problems/story.json).)
2. **A voice reads it.** Kokoro speaks the sentences. Now it is known [when every passage between two pauses begins and ends](examples/ai-11-problems/ai-11-problems-timeline.json);
   when a word comes inside of it is estimated from its place in the text.
3. **The lights are followed.** avara goes through the moving pictures before any film exists, and notes where each light appears, how it moves, and
   when the camera travels.
4. **The music is played.** The lights become notes, the zooms become glissandi, the pauses become solos, and all of it makes room for the voice.
5. **It is judged.** Is the voice clear above the music, is the music loudest at the great moment, do the words on the screen fit, at five moments of every scene? If not, avara
   says so. It is a check of samples, not a promise: do look and listen.
6. **The film is drawn**, frame by frame, and joined with its sound and subtitles.

> *Source:* "Updating a model with new knowledge after deployment without overwriting what it already knows [...] is still difficult at scale."
>
> *Film:* "Update a model, and it may lose what it already knew. That is catastrophic forgetting."

![One moment of each of the thirteen scenes](examples/ai-11-problems/ai-11-problems-scenes.jpg)

**[The whole example](examples/ai-11-problems/README.md)** has the files of each step, and what a writer of stories can learn from them.

## What it needs

avara runs on Linux and needs Kokoro for the voice, pajupilli for the music, and a language model for the story.
**[The guide](docs/Guide.md)** has the full list, every option, and how it all works. **[AGENTS.md](AGENTS.md)** is for the agent who makes a film for you.

## Where it comes from

The endless zoom began as a film about a slide deck. The orchestra is the ambient synthesizer of pajupilli, taught here to listen. The voice is
[Kokoro](https://github.com/hexgrad/kokoro). The name was there all along: a wide place, with room in it for words.

## License

Copyright 2026 Jyrki Alakuijala

[Apache License 2.0](LICENSE). Take it somewhere wide.
