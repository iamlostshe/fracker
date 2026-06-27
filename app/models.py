import uuid

from tortoise import fields, models


class Website(models.Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    name = fields.CharField(max_length=255)
    domain = fields.CharField(max_length=255)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "websites"


class Visit(models.Model):
    id = fields.IntField(pk=True)
    website = fields.ForeignKeyField("models.Website", related_name="visits")
    referrer = fields.CharField(max_length=255, null=True)
    referrer_url = fields.TextField(null=True)
    ip = fields.CharField(max_length=45)
    country = fields.CharField(max_length=100, null=True)
    city = fields.CharField(max_length=255, null=True)
    latitude = fields.FloatField(null=True)
    longitude = fields.FloatField(null=True)
    user_agent = fields.TextField(null=True)
    browser = fields.CharField(max_length=100, null=True)
    os = fields.CharField(max_length=100, null=True)
    device_type = fields.CharField(max_length=50, null=True)
    page_url = fields.TextField(null=True)
    screen_resolution = fields.CharField(max_length=20, null=True)
    language = fields.CharField(max_length=20, null=True)
    timezone = fields.CharField(max_length=50, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "visits"


class ReferrerAlias(models.Model):
    id = fields.IntField(pk=True)
    website = fields.ForeignKeyField("models.Website", related_name="referrer_liases")
    value = fields.CharField(max_length=255)
    name = fields.CharField(max_length=255)

    class Meta:
        table = "referrer_liases"
        unique_together = (("website", "value"),)
