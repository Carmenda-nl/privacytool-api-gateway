# ------------------------------------------------------------------------------------------------ #
# Copyright (c) 2026 Carmenda. All rights reserved.                                                #
# This program is distributed under the terms of the PolyForm Noncommercial License 1.0.0          #
# ------------------------------------------------------------------------------------------------ #

"""Serializers for API-Gateway endpoints."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.core.files.uploadedfile import UploadedFile

from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db.models import FileField
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _
from django.utils.translation import ngettext as _ng
from rest_framework import serializers

from api.models import DeidentificationJob, default_engine, output_path
from api.utils.uploads import get_file_path, get_metadata
from api.validators import (
    validate_file,
    validate_file_columns,
    validate_input_cols,
    validate_required_columns,
)
from preprocessing.csv_handler import load_csv
from preprocessing.datakey import datakey_metadata, load_datakey, sync_datakey
from preprocessing.encryption import decrypt_bytes, encrypt_bytes
from settings.models import ConfigValues


class ConfigValuesSerializer(serializers.ModelSerializer):
    """Serializer for the app settings persistent values."""

    first_boot = serializers.BooleanField(required=True)
    first_settings = serializers.BooleanField(read_only=True)
    language_selection = serializers.ChoiceField(choices=settings.LANGUAGES)
    available_languages = serializers.SerializerMethodField(read_only=True)
    engine_selection = serializers.ChoiceField(choices=list(settings.ENGINES), allow_blank=True, required=False)
    available_engines = serializers.SerializerMethodField(read_only=True)
    label_selection = serializers.ChoiceField(choices=['yes', 'no'], allow_blank=True, required=False)
    reusable_datakey = serializers.FileField(required=False, allow_null=True)

    def get_available_languages(self, obj: ConfigValues) -> list[dict[str, str]]:
        """Return the list of languages supported by the application."""
        return [{'code': code, 'name': str(name)} for code, name in settings.LANGUAGES]

    def get_available_engines(self, obj: ConfigValues) -> list[dict[str, str]]:
        """Return the list of engines configured for the application."""
        return [
            {'id': engine_id, 'url': engine['url'], 'port': engine['port']}
            for engine_id, engine in settings.ENGINES.items()
        ]

    def validate_reusable_datakey(self, value: UploadedFile | None) -> UploadedFile | None:
        """Validate the reusable datakey file."""
        if value:
            result = validate_file(value, datakey='datakey')
            self._datakey_properties = {
                'header': result['header'],
                'encoding': result['encoding'],
                'delimiter': result['delimiter'],
            }
        return value

    def update(self, instance: ConfigValues, validated_data: dict) -> ConfigValues:
        """Update config values, encrypting a new datakey and deleting the one it replaces or clears."""
        if validated_data.keys() - {'first_boot'}:
            validated_data['first_settings'] = True

        if 'reusable_datakey' in validated_data:
            old_datakey = instance.reusable_datakey
            new_datakey = validated_data['reusable_datakey']

            if new_datakey:
                upload = get_file_path(new_datakey)
                file_path = Path(upload[0])

                try:
                    load_csv(file_path, getattr(self, '_datakey_properties', None))
                    content = file_path.read_bytes()
                finally:
                    if upload[1]:
                        file_path.unlink(missing_ok=True)

                name = Path(new_datakey.name).with_suffix('.bin').name
                new_datakey = ContentFile(encrypt_bytes(content), name=name)
                validated_data['reusable_datakey'] = new_datakey

            if old_datakey and old_datakey.name and old_datakey != new_datakey:
                old_datakey.storage.delete(old_datakey.name)

        instance = super().update(instance, validated_data)

        reusable_datakey = instance.reusable_datakey

        if 'reusable_datakey' in validated_data and reusable_datakey:
            sync_datakey(reusable_datakey)

        return instance

    def to_representation(self, instance: ConfigValues) -> dict:
        """Return the config values, including the reusable datakey metadata."""
        representation = super().to_representation(instance)
        representation = get_metadata(representation, instance, ['reusable_datakey'])

        if isinstance(representation['reusable_datakey'], dict):
            datakey_df = load_datakey(instance.reusable_datakey, encrypted=True)
            representation['reusable_datakey'].update(datakey_metadata(datakey_df))

        return representation

    class Meta:
        model = ConfigValues
        fields = (
            'id',
            'first_boot',
            'first_settings',
            'language_selection',
            'available_languages',
            'engine_selection',
            'available_engines',
            'label_selection',
            'reusable_datakey',
        )


class JobListSerializer(serializers.ModelSerializer):
    """List deidentification jobs with basic status information."""

    details_url = serializers.SerializerMethodField()
    has_datakey = serializers.SerializerMethodField()

    class Meta:
        model = DeidentificationJob
        fields = ('job_id', 'details_url', 'has_datakey', 'status')
        read_only_fields = ('job_id', 'status')

    def get_details_url(self, obj: DeidentificationJob) -> str:
        """URL for the job details and processing information."""
        request = self.context.get('request')

        if request:
            return request.build_absolute_uri(f'/api/v1/jobs/{obj.job_id}')
        return f'/api/v1/jobs/{obj.job_id}'

    def get_has_datakey(self, obj: DeidentificationJob) -> bool:
        """Check if a datakey file has been provided for this job."""
        return bool(obj.datakey)


class JobSerializer(serializers.ModelSerializer):
    """Validate deidentification job config parameters and handle job data."""

    input_cols = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text=mark_safe(
            "Format: key=value (e.g. 'report=Report, clientname=Patient') "
            "or ('report_1=Report, report_2=Report 2, clientname=Patient') <br />"
            "Atleast one 'report' key is required."
        ),
    )
    input_file = serializers.FileField(required=False)
    datakey = serializers.FileField(required=False)
    engine = serializers.ChoiceField(choices=list(settings.ENGINES), default=default_engine, initial=default_engine)

    def get_fields(self) -> dict:
        """Make the datakey field read-only when a reusable datakey is configured in settings."""
        fields = super().get_fields()

        config_values = ConfigValues.objects.first()
        if config_values and config_values.reusable_datakey and 'datakey' in fields:
            fields['datakey'].read_only = True
            fields['datakey'].required = False

        return fields

    class Meta:
        model = DeidentificationJob
        exclude = ('zip_preview',)
        read_only_fields = (
            'output_file',
            'output_datakey',
            'log_file',
            'skipped_lines',
            'zip_file',
            'preview',
            'processed_preview',
            'status',
            'started_at',
            'completed_at',
            'error_message',
        )

    def validate_input_cols(self, value: str) -> str:
        """Validate input_cols on proper `key=value` format."""
        if not value:
            return value

        return validate_input_cols(value)

    def validate_input_file(self, value: UploadedFile) -> UploadedFile:
        """Validate the uploaded file.

        Skip validation:
            if this is an existing file path (PUT)
            if input_file is not in the request data (partial update)
        """
        if isinstance(value, str):
            # Only validate new files
            return value

        if 'input_file' not in self.initial_data:
            return value

        result = validate_file(value)

        if not hasattr(self, '_file_metadata'):
            self._file_metadata = {}

        metadata: dict = {'file_type': result['file_type']}
        if result.get('encoding'):
            metadata['encoding'] = result['encoding']
        if result.get('delimiter'):
            metadata['delimiter'] = result['delimiter']
        if result.get('header'):
            metadata['header'] = result['header']

        self._file_metadata['input_file'] = metadata

        return result['file']

    def validate_datakey(self, value: UploadedFile) -> UploadedFile | None:
        """Validate the datakey if provided and valid.

        Skip validation:
            if this is an existing file path (PUT)
            if datakey is not in the request data (partial update)

        Allow removal:
            if value is None or empty string, return None to clear the field
        """
        if isinstance(value, str):
            if not value:
                return None
            return value

        if 'datakey' not in self.initial_data:
            return value

        if value:
            result = validate_file(value, datakey='datakey')

            if not hasattr(self, '_file_metadata'):
                self._file_metadata = {}

            metadata: dict = {'file_type': result['file_type']}
            if result.get('encoding'):
                metadata['encoding'] = result['encoding']
            if result.get('delimiter'):
                metadata['delimiter'] = result['delimiter']
            if result.get('header'):
                metadata['header'] = result['header']

            self._file_metadata['datakey'] = metadata

            return result['file']
        return None

    def create(self, validated_data: dict) -> DeidentificationJob:
        """Create job, copying the reusable datakey when available."""
        job = super().create(validated_data)

        config_values = ConfigValues.objects.first()
        reusable_datakey = config_values.reusable_datakey if config_values else None

        if reusable_datakey:
            with reusable_datakey.open('rb') as source:
                filename = Path(reusable_datakey.name).with_suffix('.csv').name
                job.datakey.save(filename, ContentFile(decrypt_bytes(source.read())), save=True)

        return job

    def validate(self, attrs: dict) -> dict:
        """Require input_file on create and cross-validate input_cols against its columns."""
        if self.instance is None and not attrs.get('input_file'):
            message = _('A POST request must include an input_file. Use PUT to update an existing job.')
            raise serializers.ValidationError({'input_file': message})

        input_cols = attrs.get('input_cols')
        input_file = attrs.get('input_file')

        if 'input_cols' not in self.initial_data:
            return attrs

        if input_cols and input_file and not isinstance(input_file, str):
            validate_file_columns(input_cols, input_file)

        elif input_cols and not input_file and self.instance and self.instance.input_file:
            if self.instance.preview:
                columns = list(self.instance.preview[0].keys())
                validate_required_columns(columns, input_cols)
            else:
                validate_file_columns(input_cols, self.instance.input_file.path)

        return attrs

    def to_representation(self, instance: DeidentificationJob) -> dict:
        """Return data including files metadata, as size & built dates."""
        representation = super().to_representation(instance)

        processed = representation.get('processed_preview')
        if processed:
            metrics = processed.get('metrics', {})
            total_seconds = 0

            if instance.started_at and instance.completed_at:
                total_seconds = round((instance.completed_at - instance.started_at).total_seconds())

            hours, minutes, seconds = total_seconds // 3600, total_seconds % 3600 // 60, total_seconds % 60

            parts = []

            if hours:
                parts.append(_ng('%(count)d hour', '%(count)d hours', hours) % {'count': hours})
            if minutes:
                parts.append(_ng('%(count)d minute', '%(count)d minutes', minutes) % {'count': minutes})
            if seconds or not parts:
                parts.append(_ng('%(count)d second', '%(count)d seconds', seconds) % {'count': seconds})

            and_str = _('and')

            representation['processed_preview'] = {
                **processed,
                'metrics': {
                    'total_rows': metrics.get('total_rows'),
                    'total_time': f'{", ".join(parts[:-1])} {and_str} {parts[-1]}' if len(parts) > 1 else parts[0],
                    'time_per_row': f'{metrics.get("time_per_row", 0):.3f} ms',
                },
            }

        file_fields = [
            file.name
            for file in instance._meta.get_fields()
            if isinstance(file, FileField) and file.name in representation
        ]

        return get_metadata(representation, instance, file_fields)


class JobStatusSerializer(serializers.ModelSerializer):
    """Provide detailed information about the current state of a job."""

    progress = serializers.SerializerMethodField()

    class Meta:
        model = DeidentificationJob
        fields = ('job_id', 'status', 'progress', 'error_message')
        read_only_fields = ('job_id', 'status', 'progress', 'error_message')

    def get_progress(self, obj: DeidentificationJob) -> int:
        """Coarse progress from the DB status; the live percentage comes from the engine."""
        return 100 if obj.status == 'completed' else 0


class DatakeySerializer(serializers.Serializer):
    """Report on new clientnames for the reusable datakey; takes no input."""

    new_clients_found = serializers.IntegerField(read_only=True, required=False)
    new_clients_added = serializers.IntegerField(read_only=True, required=False)


class ZipSerializer(serializers.ModelSerializer):
    """Package the output files of a completed job into a zipfile."""

    output_fields = tuple(
        field.name
        for field in DeidentificationJob._meta.get_fields()
        if isinstance(field, FileField)
        and field.upload_to is output_path
        and field.name not in ('zip_file', 'output_datakey')
    )

    zipfile = serializers.SerializerMethodField()

    class Meta:
        model = DeidentificationJob
        fields = ('job_id', 'zipfile')
        read_only_fields = ('job_id', 'zipfile')

    def get_fields(self) -> dict:
        """Add output FileFields to generates their URLs."""
        fields = super().get_fields()
        for name in self.output_fields:
            fields[name] = serializers.FileField(read_only=True, use_url=True)

        return fields

    def get_zipfile(self, obj: DeidentificationJob) -> str:
        """Return the expected zip filename based on the output file name."""
        name = getattr(obj.output_file, 'name', None)
        if not name:
            return ''

        return f'{Path(name).stem}.zip'

    def to_representation(self, instance: DeidentificationJob) -> dict:
        """Return the zip including files metadata, as size & built dates."""
        representation = super().to_representation(instance)
        representation = get_metadata(representation, instance, self.output_fields)

        files = {}
        for field in self.output_fields:
            if isinstance(meta := representation.pop(field, None), dict):
                files[Path(meta['url']).name] = meta

        return {'zip_file': representation['zipfile'], 'files': files}
