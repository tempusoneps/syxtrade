import importlib

from core.utils import validate_pipeline_config


def load_services(config, log_queue, mode='live'):
    validate_pipeline_config(config)
    services = {}
    for group_name, group_list in config["pipeline"].items():
        loaded = []
        for service in group_list:
            if not service.get("enabled", True):
                continue
            module = importlib.import_module(service['path'])
            service_class = getattr(module, service["class"])
            service_instance = service_class(service["name"], config=service, log_queue=log_queue, mode=mode)
            loaded.append(service_instance)
        services[group_name] = loaded
    return services
