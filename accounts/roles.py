"""Role checks based on Django Groups."""


def is_admin(user):
    return user.is_superuser or user.groups.filter(name='Admin').exists()


def is_lecturer(user):
    return user.groups.filter(name='Lecturer').exists()


def is_student(user):
    return user.groups.filter(name='Student').exists()


def can_review(user):
    return is_lecturer(user) or is_admin(user)


def role_name(user):
    if is_admin(user):
        return 'Admin'
    if is_lecturer(user):
        return 'Lecturer'
    if is_student(user):
        return 'Student'
    return 'No role assigned'
