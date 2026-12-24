import pytest
from PySide6.QtCore import Qt
from dataparadox.desktop.inputs import inspect_input,InputError
from dataparadox.desktop.preview import query_page,MAX_PAGE_CELLS
from dataparadox.desktop.models import PreviewTableModel


def test_paging_filter_sort_and_readonly_model_do_not_copy_entire_dataset(tmp_path):
    p=tmp_path/'large.csv';p.write_text('g,x\n'+''.join(f'A,{i:06}\n' for i in range(10000)))
    metadata=inspect_input(p)
    request={k:metadata[k] for k in ('source_path','input_fingerprint','parse_options')}
    page=query_page(request|{'offset':100,'limit':50,'sort_column':'x','sort_direction':'descending'})
    assert len(page['rows'])==50 and page['total_rows']==10000 and page['rows'][0][1]=='009899'
    model=PreviewTableModel();model.apply_page(page)
    assert model.rowCount()==50 and not model.flags(model.index(0,0))&Qt.ItemFlag.ItemIsEditable
    filtered=query_page(request|{'filters':[{'op':'eq','column':'x','value':'000123'}]})
    assert filtered['total_rows']==1
    p.write_text('g,x\nB,0\n')
    with pytest.raises(InputError):query_page(request)
