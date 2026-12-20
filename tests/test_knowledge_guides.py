"""Library guides and curated presets for the writer knowledge picker."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.data_embedding import DataSettings
from app.domain import WriterKnowledge
from app.knowledge_presets import KNOWLEDGE_PRESETS, STYLE_PRESETS
from app.main import create_app
from tests.test_writer_module import CreativeModel

LIB = '/api/knowledge/libraries'
GUIDE = {
    'summary': '查冬至交节时刻、三候与诗文出处。',
    'topics': ['节气', '物候'],
    'questions': ['2026 年冬至几点交节？', '冬至三候是什么？'],
}


def client_for(database_url):
    return TestClient(create_app(database_url=database_url, provider=CreativeModel(),
                                 data_settings=DataSettings(model='hash')))


def test_library_guide_round_trip_and_validation(database_url):
    with client_for(database_url) as client:
        created = client.post(LIB, json={'name': '带导览的知识库'})
        assert created.status_code == 201, created.text
        library = created.json()
        assert client.get(LIB).json()[0]['guide'] is None

        saved = client.put(f'{LIB}/{library["id"]}/guide', json=GUIDE)
        assert saved.status_code == 200, saved.text
        assert saved.json()['guide'] == GUIDE
        assert client.get(LIB).json()[0]['guide'] == GUIDE

        for bad in (
            {'summary': '', 'topics': [], 'questions': []},
            {'summary': 'x' * 201, 'topics': [], 'questions': []},
            {'summary': '说明', 'topics': ['x'] * 9, 'questions': []},
            {'summary': '说明', 'topics': [], 'questions': ['x'] * 6},
            {'summary': '说明', 'topics': ['  '], 'questions': []},
            {'summary': '说明', 'topics': [], 'questions': [], 'extra': 1},
        ):
            assert client.put(f'{LIB}/{library["id"]}/guide', json=bad).status_code == 422, bad
        assert client.get(LIB).json()[0]['guide'] == GUIDE

        missing = client.put(f'{LIB}/{uuid4()}/guide', json=GUIDE)
        assert missing.status_code == 404


def test_presets_have_bounded_values_and_known_libraries(database_url):
    assert KNOWLEDGE_PRESETS and STYLE_PRESETS
    assert len({preset['id'] for preset in KNOWLEDGE_PRESETS}) == len(KNOWLEDGE_PRESETS)
    assert len({preset['id'] for preset in STYLE_PRESETS}) == len(STYLE_PRESETS)
    for preset in KNOWLEDGE_PRESETS:
        assert 1 <= len(preset['library_names']) <= 4
        assert all(name.startswith('视频创作 ') for name in preset['library_names'])
        assert len(preset['priority']) <= 150
        assert len(preset['style']) <= 300
        assert len(preset['checks']) <= 300
        assert preset['mode'] in {'bm25', 'hybrid'}
        assert preset['name'] and preset['description']
    for preset in STYLE_PRESETS:
        assert preset['name'] and 0 < len(preset['style']) <= 300

    with client_for(database_url) as client:
        response = client.get('/api/knowledge/presets')
        assert response.status_code == 200
        data = response.json()
        assert [row['id'] for row in data['presets']] == [row['id'] for row in KNOWLEDGE_PRESETS]
        assert [row['id'] for row in data['styles']] == [row['id'] for row in STYLE_PRESETS]


def test_preset_id_is_optional_and_bounded():
    selection = WriterKnowledge(preset_id=KNOWLEDGE_PRESETS[0]['id'])
    assert selection.preset_id == KNOWLEDGE_PRESETS[0]['id']
    assert WriterKnowledge().preset_id == ''
    with pytest.raises(ValidationError):
        WriterKnowledge(preset_id='x' * 81)
