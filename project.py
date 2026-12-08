from datetime import date
from validation import text, number, day, rows, require_row
TITLE = 'Placement Application Tracker'
STAGES = ('Wishlist', 'Applied', 'Assessment', 'Interview', 'Offer', 'Rejected')

def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,company TEXT NOT NULL,role TEXT NOT NULL,stage TEXT NOT NULL,follow_up TEXT NOT NULL,notes TEXT NOT NULL)')

def state(db):
    return {'applications': rows(db, 'SELECT * FROM applications ORDER BY follow_up,id'), 'today': date.today().isoformat()}

def action(db, data):
    action = text(data, 'action')
    if action == 'delete':
        identifier = number(data, 'id')
        require_row(db, 'applications', identifier)
        db.execute('DELETE FROM applications WHERE id=?', (identifier,))
    elif action == 'save':
        company, role, stage, follow_up = (text(data, 'company'), text(data, 'role'), text(data, 'stage'), day(data, 'follow_up'))
        if stage not in STAGES:
            raise ValueError('Choose a valid stage.')
        notes = data.get('notes', '')
        if not isinstance(notes, str) or len(notes) > 2000:
            raise ValueError('Notes must contain at most 2000 characters.')
        values = (company, role, stage, follow_up, notes.strip())
        if data.get('id'):
            identifier = number(data, 'id')
            require_row(db, 'applications', identifier)
            db.execute('UPDATE applications SET company=?,role=?,stage=?,follow_up=?,notes=? WHERE id=?', (*values, identifier))
        else:
            db.execute('INSERT INTO applications(company,role,stage,follow_up,notes) VALUES(?,?,?,?,?)', values)
    else:
        raise ValueError('Unknown action.')
    return {'message': 'Saved.'}
