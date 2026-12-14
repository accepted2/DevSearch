from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .utils import searchProjects, paginateProjects
from .models import Project, Tag
from .forms import ProjectForm, ReviewForm
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage

# Create your views here.


def projects(request):
    projects, search_query = searchProjects(request)
    custom_range, projects = paginateProjects(request, projects, 6)

    context = {
        "projects": projects,
        "search_query": search_query,
        "custom_range": custom_range,
        "popular_tags": ["React","Python","Django","TypeScript","Three.js","SQL"],
    }
    return render(request, "projects/projects.html", context)


def project(request, pk):

    projectObj = get_object_or_404(Project,id=pk)
    form = ReviewForm()

    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")
        profile = request.user.profile
        if projectObj.owner == profile or profile.id in projectObj.reviewer:
            messages.error(request, "This project cannot be reviewed twice or by its author.")
            return redirect("project",pk=projectObj.id)
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.project = projectObj
            review.owner = profile
            review.save()
            projectObj.getVoteCount
            messages.success(request, "Your review was successfully submitted!")
            return redirect("project",pk=projectObj.id)

    return render(
        request,
        "projects/single-projects.html",
        {
            "projectObj": projectObj,
            "form": form,
        },
    )


@login_required(login_url="login")
def createProject(request):
    profile = request.user.profile
    form = ProjectForm()
    if request.method == "POST":
        newtags = [x.strip()[:200] for x in request.POST.get("newtags","").split(",") if x.strip()][:20]
        form = ProjectForm(request.POST, request.FILES)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = profile
            project.save()

            for tag in newtags:
                tag, created = Tag.objects.get_or_create(name=tag)
                project.tags.add(tag)
            return redirect("account")

    context = {
        "form": form,
    }
    return render(request, "projects/project_form.html", context)


@login_required(login_url="login")
def updateProject(request, pk):
    profile = request.user.profile

    project = get_object_or_404(profile.project_set,id=pk)
    form = ProjectForm(instance=project)

    if request.method == "POST":
        newtags = [x.strip()[:200] for x in request.POST.get("newtags","").split(",") if x.strip()][:20]

        form = ProjectForm(request.POST, request.FILES, instance=project)
        if form.is_valid():
            project = form.save()
            project.tags.clear()
            for tag in newtags:
                tag, created = Tag.objects.get_or_create(name=tag)
                project.tags.add(tag)
            return redirect("account")

    context = {
        "form": form,
        "project": project,
    }
    return render(request, "projects/project_form.html", context)


@login_required(login_url="login")
def deleteProject(request, pk):
    profile = request.user.profile
    project = get_object_or_404(profile.project_set,id=pk)
    print(project)
    if request.method == "POST":
        project.delete()
        return redirect("projects")
    context = {
        "object": project,
    }
    return render(request, "delete_template.html", context)
