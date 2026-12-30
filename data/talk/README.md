# Background voice talks

Many lessons start with a background story: what lies behind the lesson, why it matters, where it shows up in real
life, and how the parts fit together. It is shown as normal paragraphs under the lesson title (since 2026-12-28, before
that it was only heard), and the "Listen to this lesson" bar reads it aloud.

The Cybersecurity builder writes its talks into the page (`div.vt-talk`). Every other subject keeps them here, one
file per page, so a rebuild of a page never loses them:

    data/talk/<subject>/<page>.js      for content/<subject>/<page>.html

    VT_TALK('<subject>/<page>', {
      '<lesson id>': 'The talk, plain sentences, no markup.',
      ...
    });

The lesson id is the `id` of the `article.cv-lesson` or `section.jsec` that holds the lesson.
`assets/voiceteach.js` loads the file and places each talk inside its lesson.
`tools/voice/digest.py <page>` prints the lessons of a page with their ids, to write or check talks against.
`tools/voice/check.py` reports lessons that have no talk and talk ids that match no lesson.
