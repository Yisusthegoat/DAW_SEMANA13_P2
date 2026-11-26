"""Ejemplos estructurales de OpenAPI; son ilustrativos, no evidencias de ejecución."""


def add_examples(result, generator, request, public):
    components = result.get('components', {}).get('schemas', {})

    def sample(schema, depth=0):
        if depth > 5:
            return None
        if '$ref' in schema:
            return sample(components.get(schema['$ref'].split('/')[-1], {}), depth+1)
        if 'example' in schema:
            return schema['example']
        if 'enum' in schema:
            return schema['enum'][0]
        if 'allOf' in schema:
            return sample(schema['allOf'][0], depth+1)
        kind = schema.get('type')
        if kind == 'object' or 'properties' in schema:
            return {k: sample(v, depth+1) for k, v in schema.get('properties', {}).items() if k not in ['password', 'token']}
        if kind == 'array':
            return [sample(schema.get('items', {}), depth+1)]
        if kind == 'boolean':
            return True
        if kind in ['number', 'integer']:
            return max(1, schema.get('minimum', 1))
        return {'date': '2026-12-20', 'date-time': '2026-11-26T10:00:00-05:00',
                'uri': 'http://127.0.0.1:8000/api/', 'decimal': '100.00'}.get(schema.get('format'), 'ejemplo')

    for path in result.get('paths', {}).values():
        for method, operation in path.items():
            if method not in ['get', 'post', 'put', 'patch', 'delete']:
                continue
            blocks = list(operation.get('responses', {}).values())
            if 'requestBody' in operation:
                blocks.append(operation['requestBody'])
            for block in blocks:
                for media in block.get('content', {}).values():
                    if 'examples' not in media:
                        media['examples'] = {'Estructura': {'summary': 'Ejemplo ilustrativo; sustituir IDs y valores',
                                                           'value': sample(media.get('schema', {}))}}
            for code, description in [('400', 'Validación de entrada o regla de negocio.'),
                ('401', 'Token ausente, inválido o expirado en recurso privado.'), ('403', 'Permiso insuficiente o CSRF.'),
                ('404', 'Recurso inexistente o ajeno.'), ('429', 'Límite alcanzado; consulte Retry-After.')]:
                operation['responses'].setdefault(code, {'description': description})
    return result
