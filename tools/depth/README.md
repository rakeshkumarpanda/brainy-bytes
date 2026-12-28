# Rewriting a chapter in full depth

System Design explains every idea in visible paragraphs. The older subjects keep the story of a lesson in `talk('...')`,
which is short. These two tools help to rewrite such a chapter without losing its programs, animations and tables.

1. `python3 tools/depth/deepen.py --show <topic.py>` lists the lessons of a topic file and the boxes inside them.
2. `node tools/depth/brief.js <page.html>` plays the built page and prints every program output and every animation step.
   Write the text from these real values, never from memory.
3. Write a text file. `=== lesson-id` starts a lesson, `## ` a subheading, an empty line a paragraph, `- ` a list item.
   `[[viz]]`, `[[run:key]]`, `[[pg]]`, `[[table]]` and so on put the old boxes in their place. The second box of the same
   kind in one lesson has a 2 at the end. `drop: name` leaves a box out on purpose.
4. `python3 tools/depth/deepen.py --write <topic.py> <text.txt>` writes the topic file. It stops when an old box was
   forgotten and when the text has a dash or a semicolon.
5. Build the chapter with the builder of its subject, then count the words with
   `python3 tools/depth/deepen.py --words <page.html>` and run `node tools/why-build/check.js <subject>`.

What a lesson needs: an everyday scene, how it maps to the real system, the problem before the idea, every term explained,
one calculation by hand, what the animation shows, what the program output means, the cost, when not to use it, and the
wrong belief people often have. The text may only tell the reader to use controls that the animation really has.
