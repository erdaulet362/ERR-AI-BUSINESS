# ERR Campus

Node.js 24. Run from this directory:

    node campus.mjs

Open http://127.0.0.1:8787/ and register. Each registration creates a student in one shared class. The database is stored outside GitHub under ~/.err-campus/campus.sqlite. Override CAMPUS_DIR for a separate database. Only use sample data for local evaluation.

To grant staff access, verify the registered account owner's identity and use the lowercase login on the server:

    node campus.mjs role login_name teacher
    node campus.mjs role login_name admin

Use student to revoke staff access. Role changes end existing sessions. Teachers can read and grade all students in this class. Admins also manage names and the timetable. Sessions last eight hours. Start a separate test database with node campus.test.mjs to run integration tests.

Local use only. GitHub Pages cannot run the server. Before any public deployment configure HTTPS, secure cookies, appropriate origin checks, enrollment approval, class membership controls, backups and account recovery. No demo records are imported.