---
inclusion: always
---

# Project structure

```
ghost-riders/
├── .kiro/
│   ├── specs/ghost-riders/        # requirements.md, design.md, tasks.md
│   ├── steering/                  # product.md, tech.md, structure.md
│   └── hooks/                     # automation used during the build
├── backend/
│   ├── config/                    # settings (base, dev, prod), urls, wsgi
│   ├── accounts/                  # User, sign-up, login, password reset, export, delete
│   ├── riders/                    # RiderProfile, Trick, TrickGoal
│   ├── venues/                    # Venue, public timeline
│   ├── sessions_app/              # CheckIn, matching, RideRequest, crews, SessionFeedback
│   ├── safety/                    # Block, Report, auto-hide rule
│   ├── notifications/             # Notification model and API
│   ├── demo/                      # seed_demo and clear_demo commands
│   └── manage.py
├── frontend/
│   └── src/
│       ├── api/                   # typed API client
│       ├── stores/                # Pinia stores
│       ├── views/                 # pages
│       ├── components/            # reusable components
│       ├── styles/                # design tokens and theme
│       └── router.ts
├── deploy/                        # docker-compose.yml, Caddyfile, systemd timers
├── .env.example
├── .gitlab-ci.yml
└── README.md
```

## Where things go

- A new model belongs in the Django app that owns its domain (see the list above). Don't create new apps without a clear reason.
- Each Django app has `models.py`, `services.py`, `serializers.py`, `views.py`, `urls.py`, `admin.py` and a `tests/` folder.
- The app for check-ins is called `sessions_app` to avoid clashing with `django.contrib.sessions`.
- Frontend pages go in `src/views/` and are named `<Name>View.vue`. Reusable pieces go in `src/components/`.
- Deployment files go in `deploy/`. Nothing in `deploy/` may contain real secrets.
