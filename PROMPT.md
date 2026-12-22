# How this app was made

An agent wrote this app from the prompt below: Claude Opus 5.6, in Claude Code, on 22 December 2026. Copy the prompt to your own agent, change what you like, and let it build and deploy your version.

## Prompt

```text
Build an event sign-up app with Django, ready to deploy on SmallRun. First read https://www.smallrun.app/AGENTS.md and follow its rules.

- The home page lists the coming events by date, with the places left. Anyone can open an event.
- A signed-in person can create an event with a title, a description, a place, a date and time in UTC, and a number of places from 1 to 500. They can edit or cancel an event they created.
- A signed-in person can sign up for an event and take it back. A full event takes no more people, even if two sign up at once. An event that has started or is cancelled takes nobody.
- Only the person who created an event sees the names of the people who signed up, and can download them as a CSV file that is safe to open in a spreadsheet.
- A visitor who has not signed in sees the events, and a sign-in link in place of the sign-up button.
- Do not use Django's own users, login or admin. Keep the data in SQLite. Render the pages on the server, with no JavaScript framework and no CDN. Make it look clean on a phone and in dark mode.
- Keep Django's CSRF protection on, and check every input on the server. There is no secret to enter: the app makes its own secret key on the first start and keeps it.
- Add a health check at /healthz and tests.
- Write a short README.md: what the app does, how to run it and its tests locally, and how to try it as a signed-in person with curl.

The app runs on Python 3.12. Keep the code small and easy to read. Run the tests before you finish. Do not deploy it.
```

## What was added to the prompt

The agent was also told to work in an empty folder, to write in English, to do no more than the prompt says, and to leave no build output behind. It was told where to find Python 3.12.

Not written by the agent: this file, `LICENSE`, `AGENTS.md` (a copy of https://www.smallrun.app/AGENTS.md), and in `README.md` the button and the section "Deploy your own copy". The code is as the agent left it.
