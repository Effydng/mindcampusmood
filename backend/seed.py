"""Load starter data: circles, a small self-help library and one exam period.

Run:  python seed.py
Safe to run twice; it skips anything that already exists. The resource links
are placeholders; replace them with real, vetted campus or WHO material.
"""
from datetime import date, timedelta

from app import create_app
from app.models import db, SupportCircle, Resource, ExamPeriod, Tag


def tag(name):
    t = Tag.query.filter_by(name=name).first()
    if t is None:
        t = Tag(name=name)
        db.session.add(t)
    return t


CIRCLES = [
    ("Exam Stress", "Share tips and support for exam pressure.", ["exam-stress", "time-management"]),
    ("Sleep & Rest", "Sleep struggles, routines and rest.", ["sleep"]),
    ("Anxiety Corner", "Talk about worry, nerves and coping.", ["anxiety", "breathing"]),
    ("Homesick & Adjusting", "Settling into university life.", ["loneliness", "adjustment"]),
    ("Study-Life Balance", "Balancing classes, work and rest.", ["time-management", "burnout"]),
]

RESOURCES = [
    ("Box breathing in 4 steps", "A two-minute breathing exercise to calm exam nerves.", "exercise", ["breathing", "anxiety", "exam-stress"]),
    ("Planning your revision week", "A simple timetable method for splitting revision across subjects.", "article", ["time-management", "exam-stress"]),
    ("Sleep hygiene basics", "Habits that make it easier to fall asleep before a big day.", "article", ["sleep", "exam-stress"]),
    ("Progressive muscle relaxation", "A guided audio routine for releasing tension.", "audio", ["anxiety", "sleep", "breathing"]),
    ("Feeling lonely at university?", "Why it's common and small steps that help.", "article", ["loneliness", "adjustment"]),
    ("Spotting early signs of burnout", "What burnout looks like and when to take a break.", "article", ["burnout", "time-management"]),
]


def main():
    app = create_app()
    with app.app_context():
        for name, desc, tags in CIRCLES:
            if not SupportCircle.query.filter_by(name=name).first():
                c = SupportCircle(name=name, description=desc)
                c.tags = [tag(t) for t in tags]
                db.session.add(c)
        for title, summary, ctype, tags in RESOURCES:
            if not Resource.query.filter_by(title=title).first():
                r = Resource(title=title, summary=summary, content_type=ctype, url="https://example.com/replace-me")
                r.tags = [tag(t) for t in tags]
                db.session.add(r)
        if not ExamPeriod.query.first():
            start = date.today() + timedelta(days=10)
            p = ExamPeriod(name="Sample final examinations", start_date=start,
                           end_date=start + timedelta(days=14), lead_days=14)
            p.tags = [tag("exam-stress"), tag("sleep"), tag("time-management"), tag("breathing")]
            db.session.add(p)
        db.session.commit()
        print("Seeded.", SupportCircle.query.count(), "circles,", Resource.query.count(), "resources.")


if __name__ == "__main__":
    main()
