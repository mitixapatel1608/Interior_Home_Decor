def sidebar_models(request):
    from .views import SECTIONS
    return {'sidebar_models': [{'model_name': key,'label': value[0]} for key,value in SECTIONS.items()]}
