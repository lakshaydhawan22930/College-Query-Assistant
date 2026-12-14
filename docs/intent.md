# Intent: College Query Assistant

> **What this file is:** the "why" of the project, written in plain words: what problem we solve, who for, and what's in or out.
> Read it first. If the app ever drifts away from this, the app is wrong (or this file needs updating).

## The problem
Students often need extra help from a professor before an exam or with a hard topic. Today they don't know:
- which professor is the right one for their subject or topic
- when that professor is free
- whether the professor speaks a language they're comfortable in

Asking around takes time, and requests get lost in emails and corridors.

## The idea
A small web app where:
1. A **student** finds the right professor by browsing and filtering, or by **describing their problem to a chatbot**.
2. The student **requests an appointment** in one of the professor's free time slots.
3. The **professor approves or rejects** the request.
4. After an approved consultation, the professor marks it **completed**.
5. The student **leaves a review** of the professor, the subject and the topic, which helps other students choose.

## Who it's for
| User | What they want |
|---|---|
| **Student** | Find the right professor quickly, book help, and know whether the request was accepted |
| **Professor** | See requests in one place, accept only what fits their schedule, and get feedback |
| **Admin** | Add professors (login + profile + first time slots) in one step, reset their passwords, and remove them |

## Goals
- Make the whole flow (find → request → approve → consult → review) work end to end.
- Have a chatbot that suggests **real professors from our database**, written up nicely by Gemini (free tier).
- Keep the UI clean and simple, because this is a **demo**.
- Keep secrets safe: the Gemini key and database password live only in `.env`.
- Be a learning project: readable code, step-by-step phases, and Claude Code skills and hooks used along the way.

## Not goals (out of scope for the demo)
- The actual video or chat consultation (it happens offline or in person; the app only manages the booking).
- Payments, email or SMS notifications, and calendar sync.
- Mobile app; deployment to the internet.
- Storing personal contact details (no emails or phone numbers).

## What success looks like
A person can run the demo script in under 5 minutes:
> Sign up as a student → ask the chatbot for help → book a suggested professor → log in as that professor → approve → mark completed → log back in as the student → leave a review → see the new rating on the professor's page.

Everything works without crashing. If Gemini is down or out of quota, the chatbot still shows the matching professors.
