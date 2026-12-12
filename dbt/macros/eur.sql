{% macro as_eur(column_name) %}
    cast({{ column_name }} as double)
{% endmacro %}
