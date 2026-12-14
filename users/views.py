from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Q
from .models import Profile, Message
from .forms import CustomUserCreationForm, ProfileForm, SkillForm, MessageForm
from .utils import searchProfiles, paginateProfiles

# Create your views here.


def loginUser(request):
    page = "login"
    if request.user.is_authenticated:
        return redirect("profiles")
    if request.method == "POST":
        username = request.POST["username"].lower()
        password = request.POST["password"]
        try:
            user = User.objects.get(username=username)
        except:
            messages.error(request, "Username does not exist")
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            next_url = request.GET.get("next","")
            return redirect(next_url if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()) else "account")
        else:
            messages.error(request, "Username OR password is incorrect")
    return render(request, "users/login_register.html")


def logoutUser(request):
    logout(request)
    messages.info(request, "User was Logged out!")
    return redirect("login")


def registerUser(request):
    page = "register"
    form = CustomUserCreationForm()
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.username = user.username.lower()
            user.save()

            messages.success(request, "User account was created successfully")

            login(request, user)
            return redirect("edit-account")
        else:
            messages.error(request, "An error has occurred during registration")

    context = {"page": page, "form": form}

    return render(request, "users/login_register.html", context)


def profiles(request):

    profiles, search_query = searchProfiles(request)

    custom_range, profiles = paginateProfiles(request, profiles, 6)

    context = {
        "profiles": profiles,
        "search_query": search_query,
        "custom_range": custom_range,
        "popular_skills": ["React","Python","Django","TypeScript","Three.js","Playwright"],
    }
    return render(request, "users/profiles.html", context)


def userProfile(request, pk):

    profile = get_object_or_404(Profile,id=pk)
    topSkills = profile.skill_set.exclude(description__exact="")  # type: ignore
    otherSkills = profile.skill_set.filter(description="")  # type: ignore
    context = {
        "profile": profile,
        "topSkills": topSkills,
        "otherSkills": otherSkills,
    }
    return render(request, "users/user-profile.html", context)


@login_required(login_url="login")
def userAccount(request):
    profile = request.user.profile

    skills = profile.skill_set.all()
    projects = profile.project_set.order_by("created")
    context = {
        "profile": profile,
        "skills": skills,
        "projects": projects,
    }
    return render(request, "users/account.html", context)


@login_required(login_url="login")
def editAccount(request):
    profile = request.user.profile
    form = ProfileForm(instance=profile)
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()

            return redirect("account")

    context = {
        "form": form,
    }
    return render(request, "users/profile_form.html", context)


@login_required(login_url="login")
def createSkill(request):
    profile = request.user.profile
    form = SkillForm()

    if request.method == "POST":
        form = SkillForm(request.POST)
        if form.is_valid():
            skill = form.save(commit=False)
            skill.owner = profile
            skill.save()
            messages.success(request, "Skill was added successfully")

            return redirect("account")
    context = {
        "form": form,
    }
    return render(request, "users/skill_form.html", context)


@login_required(login_url="login")
def updateSkill(request, pk):
    profile = request.user.profile
    skill = get_object_or_404(profile.skill_set,id=pk)
    form = SkillForm(instance=skill)

    if request.method == "POST":
        form = SkillForm(request.POST, instance=skill)
        if form.is_valid():
            form.save()
            messages.success(request, "Skill was updated successfully")
            return redirect("account")
    context = {
        "form": form,
    }
    return render(request, "users/skill_form.html", context)


@login_required(login_url="login")
def deleteSkill(request, pk):
    profile = request.user.profile
    skill = get_object_or_404(profile.skill_set,id=pk)
    if request.method == "POST":
        skill.delete()
        messages.success(request, "Skill was deleted successfully")
        return redirect("account")
    context = {
        "object": skill,
    }
    return render(request, "delete_template.html", context)


@login_required(login_url="login")
def inbox(request):
    profile = request.user.profile
    messageRequests = profile.messages.all()
    unreadCount = messageRequests.filter(is_read=False).count()
    context = {
        "messageRequests": messageRequests,
        "unreadCount": unreadCount,
    }

    return render(request, "users/inbox.html", context)


@login_required(login_url="login")
def viewMessage(request, pk):

    profile = request.user.profile
    message = get_object_or_404(profile.messages,id=pk)
    if message.is_read == False:
        message.is_read = True
        message.save()
    context = {"message": message}

    return render(request, "users/message.html", context)


def createMessage(request, pk):
    recipient = get_object_or_404(Profile,id=pk)
    form = MessageForm()

    try:
        sender = request.user.profile
    except:
        sender = None

    if request.method == "POST":
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.sender = sender
            message.recipient = recipient

            if sender:
                message.name = sender.name
                message.email = sender.email

            message.save()
            messages.success(request, "Your message was successfully sent!")
            return redirect("user-profile", pk=recipient.id)

    context = {"recipient": recipient, "form": form, "sender": sender}
    return render(request, "users/message_form.html", context)
