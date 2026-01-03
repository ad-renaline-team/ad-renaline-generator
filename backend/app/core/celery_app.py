from celery import Celery

app = Celery(
    "app.celery_app",
    broker="pyamqp://user:user@rabbitmq:5672//",
    backend="rpc://",
    broker_connection_retry_on_startup=True,
    #include=["app.tasks",],
)
