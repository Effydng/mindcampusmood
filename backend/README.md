# Peer Support Community and Educational Self-Help Resources (backend)

MindCampus module 3. Flask + SQLAlchemy. Runs on SQLite out of the box and on
MySQL by setting `DATABASE_URL`.

## Run it

```
pip install -r requirements.txt
python seed.py          # adds sample circles, resources and an exam period
python run.py           # starts http://127.0.0.1:5001
pytest                  # runs all tests
```

## Files

| File | What it is |
|---|---|
| `config.py` | Settings: database address, Stress Session lead days. |
| `run.py` | Starts the server. |
| `seed.py` | Fills the database with sample data for demos. |
| `app/__init__.py` | Builds the Flask app and plugs in the three route files. |
| `app/models.py` | The database tables. |
| `app/auth.py` | Temporary login stand-in (headers) and pseudonym maker. Replace with the User Management module later. |
| `app/detection.py` | Keyword checker for risky posts. Replace with the Assessment & Crisis Detection module later. |
| `app/community.py` | Circles, posts, comments, reports. |
| `app/library.py` | Self-help library, recommendations, exam periods, Stress Session Mode. |
| `app/moderation.py` | Flag review queue, remove/dismiss, admin summary. |
| `app/serializers.py` | Turns database rows into safe JSON (never includes the anonymous token). |
| `tests/test_peer_support.py` | Automatic tests. |

## Temporary login (until User Management is ready)

Send two headers with every request:

```
X-Anon-Token: any-text-you-like     (the student's anonymous token)
X-Role: student | moderator | counselor | admin
```

## Endpoints (all start with /api)

| Method and path | Who | What |
|---|---|---|
| GET /circles | anyone signed in | List Support Circles |
| POST /circles | moderator, admin | Create a circle |
| GET /circles/{id}/posts | anyone | List visible posts (page, per_page) |
| POST /circles/{id}/posts | student | Create a post (title, body, kind = tip or question) |
| GET /posts/{id} | anyone | One post with comments |
| DELETE /posts/{id} | author | Remove own post |
| POST /posts/{id}/comments | student | Add a comment |
| DELETE /comments/{id} | author | Remove own comment |
| POST /posts/{id}/report | student | Report a post to moderators |
| GET /resources?tag=&q= | anyone | Search the self-help library |
| GET /resources/tags | anyone | All tags in use |
| GET /resources/recommended?tags=a,b | anyone | Resources ranked by matching tags |
| POST /resources | counselor, admin | Add a resource (needs at least one tag) |
| DELETE /resources/{id} | counselor, admin | Retire a resource |
| GET /exam-periods | anyone | List exam periods |
| POST /exam-periods | counselor, admin | Add a period (name, start_date, end_date, lead_days, tags) |
| DELETE /exam-periods/{id} | counselor, admin | Delete a period |
| GET /stress-session?date= | anyone | Stress Session Mode: is it on, and what to recommend |
| GET /moderation/flags | moderator, counselor | Review queue, high risk first |
| POST /moderation/flags/{id}/resolve | moderator, counselor | action = remove or dismiss |
| GET /moderation/summary | moderator, counselor, admin | Counts only; small numbers shown as "<5" |

## Privacy rules built in

- The anonymous token is stored with posts and comments but never returned. Clients get a pseudonym.
- Only shared posts and comments are checked. Private journals and mood notes never reach this module.
- Flagged content is readable only by moderators and counselors. Admins get counts only.
- Exam periods do not lower the detection threshold.

## Hand-offs to other modules

1. **Login:** replace `current_identity()` in `app/auth.py`.
2. **Text checking:** replace `analyze()` in `app/detection.py` (same inputs and outputs).
3. **Moderator screen:** the dashboard calls `GET /moderation/flags` and `POST /moderation/flags/{id}/resolve`.
