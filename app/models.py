import os, math

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

User = get_user_model()


def calculate_level(xp, current_level=1):
    return math.floor((-85 + math.sqrt(85**2 + 20*(90+xp)))/10)


def avatar_upload_path(instance, filename):
    base_name = os.path.basename(filename)
    return f"avatars/{instance.user.id}_{base_name}"


class Profile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="Пользователь"
    )
    bio = models.TextField(blank=True, verbose_name="О себе")
    avatar = models.ImageField(upload_to=avatar_upload_path, blank=True, verbose_name="Аватар")
    timezone = models.CharField(
        max_length=50,
        default="Europe/Moscow",
        verbose_name="Часовой пояс"
    )
    github = models.CharField(max_length=100, blank=True, verbose_name="GitHub")
    display_name = models.CharField(max_length=100, blank=True, verbose_name="Отображаемое имя")
    coins = models.PositiveIntegerField(default=0, verbose_name="Монеты")

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def save(self, *args, **kwargs):
        display_name = (self.display_name or "").strip()

        if not display_name and self.user_id:
            display_name = self.user.username

        if display_name:
            self.display_name = display_name
            if self.user_id and self.user.username != display_name:
                User.objects.filter(pk=self.user_id).update(username=display_name)
                self.user.username = display_name

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Профиль {self.user}"


class Team(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название команды")
    description = models.TextField(blank=True, verbose_name="Описание")
    invite_code = models.CharField(max_length=8, unique=True, verbose_name="Код приглашения")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="owned_teams",
        verbose_name="Владелец"
    )

    class Meta:
        verbose_name = "Команда"
        verbose_name_plural = "Команды"

    def __str__(self):
        return self.name


class TeamMember(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Владелец"
        ADMIN = "admin", "Администратор"
        MEMBER = "member", "Участник"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="team_memberships",
        verbose_name="Пользователь"
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name="Команда"
    )
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.MEMBER,
        verbose_name="Роль"
    )
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата вступления")

    class Meta:
        verbose_name = "Участник команды"
        verbose_name_plural = "Участники команды"
        unique_together = ("user", "team")

    def __str__(self):
        return f"{self.user} - {self.team} ({self.role})"


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name="Название")
    color = models.CharField(max_length=7, default="#3B82F6", verbose_name="Цвет")
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="tags",
        verbose_name="Команда"
    )

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"
        unique_together = ("name", "team")

    def __str__(self):
        return self.name


class Project(models.Model):
    name = models.CharField(max_length=150, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    visible_tasks_per_column = models.PositiveSmallIntegerField(
        default=4,
        verbose_name="Видимых задач в колонке",
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="projects",
        verbose_name="Команда"
    )
    teamlead = models.ForeignKey(
        TeamMember,
        on_delete=models.PROTECT,
        related_name="led_projects",
        verbose_name="Тимлид"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ["-created_at"]
        unique_together = ("team", "name")

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.teamlead_id and self.team_id and self.teamlead.team_id != self.team_id:
            raise ValidationError(
                {"teamlead": "Тимлид проекта должен быть участником выбранной команды."}
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def create_for_member(cls, member, *, name, description=""):
        return cls.objects.create(
            name=name,
            description=description,
            team=member.team,
            teamlead=member,
        )

    def user_has_access(self, user):
        return self.team.members.filter(user=user).exists()


class Task(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        URGENT = "urgent", "Срочный"
        IMPORTANT = "very important", "Очень срочный"

    class Status(models.TextChoices):
        TODO = "todo", "К выполнению"
        IN_PROGRESS = "in_progress", "В работе"
        REVIEW = "review", "На проверке"
        DONE = "done", "Выполнено"

    title = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
        verbose_name="Статус"
    )
    priority = models.CharField(
        max_length=14,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name="Приоритет"
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="tasks",
        verbose_name="Команда"
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="tasks",
        verbose_name="Проект"
    )
    assignee = models.ForeignKey(
        TeamMember,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
        verbose_name="Исполнитель"
    )
    author = models.ForeignKey(
        TeamMember,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_tasks",
        verbose_name="Автор"
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="tasks", verbose_name="Теги")
    due_date = models.DateTimeField(default=timezone.now, verbose_name="Срок выполнения")
    xp_reward = models.PositiveIntegerField(default=10, verbose_name="Награда XP")
    coins_reward = models.PositiveIntegerField(default=0, verbose_name="Награда монет")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата завершения")

    class Meta:
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.project_id and self.team_id and self.project.team_id != self.team_id:
            raise ValidationError({"project": "Проект должен принадлежать той же команде, что и задача."})

    def get_absolute_url(self):
        return reverse("app:task-detail", args=[self.pk])

    @property
    def is_overdue(self):
        return bool(
            self.due_date
            and self.status != self.Status.DONE
            and self.due_date < timezone.now()
        )

    def complete(self):
        self.status = self.Status.DONE
        self.completed_at = timezone.now()
        self.save()
        if self.assignee and self.assignee.user.profile:
            profile = self.assignee.user.profile
            profile.coins += self.coins_reward
            profile.save()


class Comment(models.Model):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="Задача"
    )
    author = models.ForeignKey(
        TeamMember,
        on_delete=models.SET_NULL,
        null=True,
        related_name="comments",
        verbose_name="Автор"
    )
    content = models.TextField(verbose_name="Содержание")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ["created_at"]

    def __str__(self):
        return f"Комментарий к {self.task} от {self.author}"


class Achievement(models.Model):
    class Category(models.TextChoices):
        TASK = "task", "Задачи"
        STREAK = "streak", "Серия"
        TEAM = "team", "Команда"
        SPECIAL = "special", "Особое"

    code = models.SlugField(max_length=50, unique=True, blank=True, null=True, verbose_name="Код")
    name = models.CharField(max_length=100, unique=True, verbose_name="Название")
    description = models.TextField(verbose_name="Описание")
    category = models.CharField(
        max_length=10,
        choices=Category.choices,
        verbose_name="Категория"
    )
    icon = models.CharField(max_length=50, blank=True, verbose_name="Иконка")
    xp_reward = models.PositiveIntegerField(default=0, verbose_name="Награда XP")
    requirement = models.PositiveIntegerField(default=1, verbose_name="Требование")
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="achievements",
        verbose_name="Команда",
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "Достижение"
        verbose_name_plural = "Достижения"

    def __str__(self):
        return self.name


class UserAchievement(models.Model):
    user = models.ForeignKey(
        TeamMember,
        on_delete=models.CASCADE,
        related_name="achievements",
        verbose_name="Пользователь"
    )
    achievement = models.ForeignKey(
        Achievement,
        on_delete=models.CASCADE,
        related_name="users",
        verbose_name="Достижение"
    )
    earned_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата получения")

    class Meta:
        verbose_name = "Полученное достижение"
        verbose_name_plural = "Полученные достижения"
        unique_together = ("user", "achievement")

    def __str__(self):
        return f"{self.user} - {self.achievement}"


class UserStats(models.Model):
    user = models.ForeignKey(
        TeamMember,
        on_delete=models.CASCADE,
        related_name="stats",
        verbose_name="Пользователь"
    )
    xp = models.PositiveIntegerField(default=0, verbose_name="Опыт")
    level = models.PositiveIntegerField(default=1, verbose_name="Уровень")
    completed_tasks = models.PositiveIntegerField(default=0, verbose_name="Выполнено задач")
    current_streak = models.PositiveIntegerField(default=0, verbose_name="Текущая серия")
    longest_streak = models.PositiveIntegerField(default=0, verbose_name="Лучшая серия")
    last_activity = models.DateTimeField(null=True, blank=True, verbose_name="Последняя активность")

    class Meta:
        verbose_name = "Статистика пользователя"
        verbose_name_plural = "Статистика пользователей"
        unique_together = ("user",)

    def __str__(self):
        return f"{self.user} - Level {self.level} ({self.xp} XP)"

    def add_xp(self, amount):
        self.xp += amount
        self.level = calculate_level(self.xp, self.level)
        self.save()


class Notification(models.Model):
    class Type(models.TextChoices):
        TASK_ASSIGNED = "task_assigned", "Назначена задача"
        TASK_COMPLETED = "task_completed", "Задача выполнена"
        MENTION = "mention", "Упоминание"
        ACHIEVEMENT = "achievement", "Достижение"
        TEAM_INVITE = "team_invite", "Приглашение в команду"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="Пользователь"
    )
    type = models.CharField(
        max_length=20,
        choices=Type.choices,
        verbose_name="Тип"
    )
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    message = models.TextField(verbose_name="Сообщение")
    link = models.CharField(max_length=200, blank=True, verbose_name="Ссылка")
    is_read = models.BooleanField(default=False, verbose_name="Прочитано")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Уведомление"
        verbose_name_plural = "Уведомления"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.type} - {self.title}"


class ShopItem(models.Model):
    class ItemType(models.TextChoices):
        AVATAR_BORDER = "avatar_border", "Рамка аватара"
        THEME = "theme", "Тема сайта"
        BANNER = "banner", "Баннер"
        FONT = "font", "Шрифт"

    title = models.CharField(max_length=200, verbose_name="Заголовок")
    description = models.CharField(max_length=2000, verbose_name="Описание")
    type = models.CharField(choices=ItemType, max_length=200, verbose_name="Тип предмета")
    price = models.PositiveIntegerField(verbose_name="Цена")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    image = models.ImageField(upload_to="shop/", blank=True, verbose_name="Изображение")

    class Meta:
        verbose_name = "Предмет магазина"
        verbose_name_plural = "Предметы магазина"
        ordering = ["type", "price"]

    def __str__(self):
        return f"{self.title} ({self.price} XP)"

    def formatted_price(self):
        return f"{self.price} XP"

    def is_free(self):
        return self.price == 0


class UserStyle(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="styles",
        verbose_name="Пользователь"
    )
    style = models.ForeignKey(
        ShopItem,
        on_delete=models.CASCADE,
        related_name="owners",
        verbose_name="Стиль"
    )
    purchased_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата покупки")
    is_active = models.BooleanField(default=False, verbose_name="Активен")

    class Meta:
        verbose_name = "Стиль пользователя"
        verbose_name_plural = "Стили пользователей"
        unique_together = ("user", "style")

    def __str__(self):
        return f"{self.user} - {self.style.title}"

    def activate(self):
        UserStyle.objects.filter(user=self.user, style__type=self.style.type).update(is_active=False)
        self.is_active = True
        self.save()

    @classmethod
    def purchase(cls, user, style):
        from django.db import transaction
        with transaction.atomic():
            user_stats = UserStats.objects.select_for_update().get(user__user=user)
            if user_stats.xp < style.price:
                return False
            user_stats.xp -= style.price
            user_stats.save()
            return cls.objects.create(user=user, style=style, is_active=True)

    @classmethod
    def get_active_style(cls, user, item_type):
        return cls.objects.filter(user=user, style__type=item_type, is_active=True).first()

    @classmethod
    def user_has_style(cls, user, style):
        return cls.objects.filter(user=user, style=style).exists()
