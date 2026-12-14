"""Synthetic developers and projects for a public demo, isolated from old data."""
import json
from pathlib import Path
DATA = json.loads(r'''[{"id":"alex","name":"Alex Morgan","role":"Frontend engineer","skills":["React","TypeScript","CSS","Accessibility"],"bio":"Designs responsive interfaces with accessible components and predictable state.","projects":[{"title":"Component workshop","description":"Reusable component library for a design system, with documented states and accessibility checks.","tags":["React","TypeScript","Storybook"],"image":"alex-1.svg"},{"title":"Interface audit","description":"An illustrative dashboard for tracking accessibility issues across a website.","tags":["React","Playwright","CSS"],"image":"alex-2.svg"}]},{"id":"mia","name":"Mia Chen","role":"Backend engineer","skills":["Python","Django","PostgreSQL","REST API"],"bio":"Builds well-structured APIs, data models and reliable background workflows.","projects":[{"title":"Inventory API","description":"Concept for an inventory API with stock reservations and role-based operations.","tags":["Python","Django","PostgreSQL"],"image":"mia-1.svg"},{"title":"Order monitor","description":"A concept for tracking order state and fulfillment events in a backend service.","tags":["Python","REST API","Redis"],"image":"mia-2.svg"}]},{"id":"sam","name":"Sam Rivera","role":"Full-stack developer","skills":["TypeScript","Node.js","React","SQL"],"bio":"Connects product interfaces to dependable services, with attention to the whole user journey.","projects":[{"title":"Team workspace","description":"A project concept for managing shared tasks and team workspaces.","tags":["React","Node.js","SQL"],"image":"sam-1.svg"},{"title":"Expense tracker","description":"A sample budget and expense interface with category filters.","tags":["TypeScript","React","SQL"],"image":"sam-2.svg"}]},{"id":"nina","name":"Nina Park","role":"3D web developer","skills":["Three.js","WebGL","JavaScript","Blender"],"bio":"Experiments with interactive 3D scenes, materials and real-time visualization.","projects":[{"title":"Material studio","description":"An interactive material configurator concept for comparing surface finishes.","tags":["Three.js","WebGL","JavaScript"],"image":"nina-1.svg"},{"title":"Orbit explorer","description":"An illustrative educational orbital visualization concept.","tags":["Three.js","WebGL"],"image":"nina-2.svg"}]},{"id":"leo","name":"Leo Martins","role":"QA automation engineer","skills":["Playwright","Python","CI/CD","Testing"],"bio":"Creates repeatable browser tests, useful test reports and regression coverage.","projects":[{"title":"Regression board","description":"A sample test reporting interface for tracking pass, fail and skipped results.","tags":["Playwright","Python","CI/CD"],"image":"leo-1.svg"}]},{"id":"olena","name":"Olena Kovalenko","role":"Product designer","skills":["Figma","UI/UX","Accessibility","Prototyping"],"bio":"Explores practical product flows, design systems and accessible interaction patterns.","projects":[{"title":"Research library","description":"A concept for organizing research notes and design decisions.","tags":["Figma","UI/UX","Accessibility"],"image":"olena-1.svg"}]},{"id":"noah","name":"Noah Patel","role":"Data engineer","skills":["Python","SQL","Pandas","ETL"],"bio":"Works with data validation, structured pipelines and reproducible reports.","projects":[{"title":"Pipeline monitor","description":"Illustrative status board for data quality and scheduled transformations.","tags":["Python","SQL","ETL"],"image":"noah-1.svg"}]},{"id":"ella","name":"Ella Novak","role":"Mobile developer","skills":["React Native","TypeScript","Expo","SQLite"],"bio":"Builds mobile interfaces with offline-first patterns and thoughtful navigation.","projects":[{"title":"Offline notebook","description":"An example mobile concept for offline notes and local synchronization.","tags":["React Native","Expo","SQLite"],"image":"ella-1.svg"}]}]''')
ASSETS = {p["id"]+".svg" for p in DATA} | {project["image"] for p in DATA for project in p["projects"]}
def context(request):
    return {"portfolio_demo":True}
def demo_image(request, filename):
    from django.conf import settings
    from django.http import FileResponse, Http404
    if not getattr(settings,"PORTFOLIO_DEMO",False) or filename not in ASSETS:
        raise Http404
    response=FileResponse((settings.BASE_DIR/"static"/"demo"/filename).open("rb"),content_type="image/svg+xml")
    response["X-Content-Type-Options"]="nosniff"
    return response
def seed():
    from django.conf import settings
    from django.contrib.auth import get_user_model
    from django.db import transaction
    from users.models import Profile,Skill
    from projects.models import Project,Tag
    assert settings.PORTFOLIO_DEMO
    User=get_user_model()
    with transaction.atomic():
        for item in DATA:
            username="demo-"+item["id"]
            user=User.objects.filter(username=username).first()
            if user is None:
                user=User(username=username,first_name=item["name"],email=username+"@example.invalid",is_active=False)
                user.set_unusable_password()
                User.objects.bulk_create([user]) # No signup emails or user signal side effects.
            profile,_=Profile.objects.get_or_create(user=user,defaults={"username":username,"name":item["name"],"email":user.email,"short_intro":item["role"],"bio":"Fictional demo profile. "+item["bio"],"location":"Remote · Demo profile","profile_image":"demo/"+item["id"]+".svg"})
            for skill in item["skills"]:
                Skill.objects.get_or_create(owner=profile,name=skill,defaults={"description":""})
            for project in item["projects"]:
                p,_=Project.objects.get_or_create(owner=profile,title=project["title"],defaults={"description":"Illustrative project concept for the DevSearch demo. "+project["description"],"featured_image":"demo/"+project["image"]})
                for label in project["tags"]:
                    tag,_=Tag.objects.get_or_create(name=label)
                    p.tags.add(tag)
    print("DEVSEARCH_DEMO_SEED_OK profiles=8 projects=12")
def bootstrap():
    import os
    import django
    from django.core.management import call_command
    django.setup()
    from django.conf import settings
    lock_path=settings.BASE_DIR/".portfolio-demo.lock"
    with lock_path.open("a+b") as lock:
        if os.name=="posix":
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX)
        call_command("migrate",interactive=False,verbosity=0)
        seed()
        from django.test import Client
        from django.test.utils import override_settings
        from users.models import Profile
        from projects.models import Project
        from django.urls import reverse
        with override_settings(ALLOWED_HOSTS=["testserver"]):
            client=Client()
            assert Profile.objects.filter(username__startswith="demo-").count()==8
            assert Project.objects.filter(owner__username__startswith="demo-").count()==12
            assert client.get("/").status_code==200
            assert client.get(reverse("projects"),{"search_query":"React"}).status_code==200
            assert client.get(reverse("user-profile",args=[Profile.objects.filter(username__startswith="demo-").first().id])).status_code==200
            assert client.get(reverse("project",args=[Project.objects.filter(owner__username__startswith="demo-").first().id])).status_code==200
            assert client.get(reverse("login")).status_code==200
            assert client.get(reverse("register")).status_code==200
            from django.contrib.auth import get_user_model
            from django.db import transaction
            from users.models import Skill,Message
            import uuid
            with transaction.atomic():
                try:
                    username="smoke-"+uuid.uuid4().hex[:12]
                    User=get_user_model()
                    user=User.objects.create_user(username=username,first_name="Smoke Test",email=username+"@example.invalid",password=None)
                    client.force_login(user)
                    profile=user.profile
                    assert client.get(reverse("account")).status_code==200
                    assert client.get(reverse("edit-account")).status_code==200
                    assert client.get(reverse("inbox")).status_code==200
                    assert client.post(reverse("create-skill"),{"name":"Smoke skill","description":"Test only"}).status_code==302
                    assert Skill.objects.filter(owner=profile,name="Smoke skill").exists()
                    assert client.get(reverse("create-project")).status_code==200
                    assert client.post(reverse("create-project"),{"title":"Smoke project","description":"Test only","newtags":"React, Python","demo_link":"","source_link":""}).status_code==302
                    project=Project.objects.get(owner=profile,title="Smoke project")
                    assert project.tags.count()==2
                    assert client.get(reverse("project",args=[project.pk])).status_code==200
                    recipient=Profile.objects.filter(username__startswith="demo-").first()
                    assert client.get(reverse("create-message",args=[recipient.pk])).status_code==200
                    assert client.post(reverse("create-message",args=[recipient.pk]),{"subject":"Smoke","body":"Test only"}).status_code==302
                    message=Message.objects.get(sender=profile,recipient=recipient,subject="Smoke")
                    assert client.get(reverse("message",args=[message.pk])).status_code==404
                    demo_project=Project.objects.filter(owner=recipient).first()
                    assert client.post(reverse("project",args=[demo_project.pk]),{"value":"up","body":"Smoke review"}).status_code==302
                    demo_project.refresh_from_db();assert demo_project.vote_total==1
                    print("DEVSEARCH_WORKSPACE_FLOW_OK",flush=True)
                finally:
                    transaction.set_rollback(True)
        print("DEVSEARCH_DEMO_HTTP_OK",flush=True)

def public_image(request, filename):
    # Only serve raster images explicitly attached to a public profile or project.
    from pathlib import Path
    from django.conf import settings
    from django.http import FileResponse,Http404
    from users.models import Profile
    from projects.models import Project
    from django.templatetags.static import static
    from django.shortcuts import redirect
    if not getattr(settings,"PORTFOLIO_DEMO",False):
        raise Http404
    if filename=="profiles/user-default.png":
        return redirect(static("images/profiles/user-default.png"))
    if filename=="default.jpg":
        return redirect(static("images/default.jpg"))
    root=Path(settings.MEDIA_ROOT).resolve()
    path=(root/filename).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() not in {".jpg",".jpeg",".png",".webp",".gif"} or not path.is_file():
        raise Http404
    if not (Profile.objects.filter(profile_image=filename).exists() or Project.objects.filter(featured_image=filename).exists()):
        raise Http404
    response=FileResponse(path.open("rb"))
    response["X-Content-Type-Options"]="nosniff"
    return response
