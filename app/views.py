from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render
def leaders_page(request: WSGIRequest):
    context = {
        'pagename': "Таблица лидеров",
        #'users': ПУТЬ К БД С ЛИДЕРАМИ
    }
    return render(request, 'leaderboard.html', context)
