import React, { useEffect, useState } from 'react';
import { Plus, Search, Trash2, Edit2 } from 'lucide-react';
import { getApiErrorMessage } from '../../api/client';
import documentsService from '../../services/documentsService';
import { DocumentItem } from '../../types';
import LoadingSpinner from '../../components/LoadingSpinner';
import ErrorState from '../../components/ErrorState';
import EmptyState from '../../components/EmptyState';
import Modal from '../../components/Modal';
import FormInput from '../../components/FormInput';
import { useToast } from '../../context/ToastContext';

export const AdminDocumentsPage: React.FC = () => {
  const { success, error: showError } = useToast();
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);

  const [name, setName] = useState('');
  const [category, setCategory] = useState<DocumentItem['category']>('identity');
  const [description, setDescription] = useState('');
  const [acceptableProofs, setAcceptableProofs] = useState('');
  const [instructions, setInstructions] = useState('');
  const [services, setServices] = useState('');

  const fetchDocuments = async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const list = await documentsService.getAllDocuments({ activeOnly: false });
      setDocs(list);
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load document specifications.'));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const openCreateModal = () => {
    setEditingId(null);
    setName('');
    setCategory('identity');
    setDescription('');
    setAcceptableProofs('');
    setInstructions('');
    setServices('');
    setIsModalOpen(true);
  };

  const openEditModal = (doc: DocumentItem) => {
    setEditingId(doc.id);
    setName(doc.name);
    setCategory(doc.category);
    setDescription(doc.description);
    setAcceptableProofs(doc.acceptableProofs.join(', '));
    setInstructions(doc.instructions);
    setServices(doc.services.join(', '));
    setIsModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !description.trim()) {
      showError('Document name and description are required.');
      return;
    }

    const proofsList = acceptableProofs
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const servicesList = services
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    setIsSaving(true);
    try {
      if (editingId) {
        const updated = await documentsService.updateDocument(editingId, {
          name: name.trim(),
          category,
          description: description.trim(),
          acceptableProofs: proofsList,
          instructions: instructions.trim(),
          services: servicesList,
        });
        setDocs((prev) => prev.map((d) => (d.id === editingId ? updated : d)));
        success(`Document "${updated.name}" updated.`);
      } else {
        const created = await documentsService.createDocument({
          name: name.trim(),
          category,
          description: description.trim(),
          acceptableProofs: proofsList,
          instructions: instructions.trim(),
          services: servicesList,
        });
        setDocs((prev) => [created, ...prev]);
        success(`Document "${created.name}" created.`);
      }
      setIsModalOpen(false);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to save document specification.'));
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (id: string, docName: string) => {
    if (!window.confirm(`Delete document rule "${docName}"?`)) return;
    try {
      await documentsService.deleteDocument(id);
      setDocs((prev) => prev.filter((d) => d.id !== id));
      success(`Document "${docName}" deleted.`);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to delete document.'));
    }
  };

  const filtered = docs.filter(
    (d) =>
      d.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      d.category.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white">
            Document Requirements Registry
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Manage acceptable proofs and normalized service document mappings.
          </p>
        </div>

        <button
          onClick={openCreateModal}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-teal hover:bg-teal-600 text-white text-xs font-bold shadow-sm transition-all active:scale-95 shrink-0"
        >
          <Plus className="w-4 h-4" />
          <span>Add Document Rule</span>
        </button>
      </div>

      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Filter document rules..."
          className="w-full pl-10 pr-4 py-2 rounded-xl text-xs bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 outline-none focus:border-teal"
        />
      </div>

      {isLoading ? (
        <LoadingSpinner message="Loading document specifications..." />
      ) : loadError ? (
        <ErrorState title="Unable to Load Documents" message={loadError} onRetry={fetchDocuments} />
      ) : filtered.length === 0 ? (
        <EmptyState title="No document rules found" message="Add a document specification to get started." />
      ) : (
        <div className="bg-white dark:bg-navy-900 rounded-2xl border border-slate-200 dark:border-navy-700 shadow-civic overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-navy-800/60 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-100 dark:border-navy-800">
                <tr>
                  <th className="py-3.5 px-4">Document</th>
                  <th className="py-3.5 px-4">Category</th>
                  <th className="py-3.5 px-4">Acceptable Proofs</th>
                  <th className="py-3.5 px-4">Mapped Services</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-navy-800 font-medium text-navy-900 dark:text-slate-200">
                {filtered.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/50 dark:hover:bg-navy-800/40">
                    <td className="py-3.5 px-4">
                      <div className="font-bold">{doc.name}</div>
                      <div className="text-[10px] text-slate-400 truncate max-w-xs">{doc.description}</div>
                    </td>
                    <td className="py-3.5 px-4 uppercase text-[10px] font-bold">{doc.category}</td>
                    <td className="py-3.5 px-4 text-[11px]">{doc.acceptableProofs.length} proofs</td>
                    <td className="py-3.5 px-4 text-[11px]">{doc.services.join(', ') || '—'}</td>
                    <td className="py-3.5 px-4 text-right space-x-1">
                      <button
                        onClick={() => openEditModal(doc)}
                        className="p-1.5 text-slate-400 hover:text-teal rounded-lg hover:bg-teal-50 dark:hover:bg-teal-950/40"
                        title="Edit document"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(doc.id, doc.name)}
                        className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40"
                        title="Delete document"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingId ? 'Edit Document Requirement' : 'Create Document Requirement'}
        maxWidth="lg"
      >
        <form onSubmit={handleSave} className="space-y-4">
          <FormInput
            label="Document Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Aadhaar Card / e-Aadhaar"
            required
          />

          <div className="space-y-1.5 text-left">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
              Category
            </label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as DocumentItem['category'])}
              className="w-full py-2.5 px-3 rounded-xl border border-slate-200 dark:border-navy-700 bg-white dark:bg-navy-950 text-navy-900 dark:text-white text-xs outline-none focus:border-teal"
            >
              <option value="identity">Identity</option>
              <option value="address">Address</option>
              <option value="dob">Date of Birth</option>
              <option value="income">Income</option>
              <option value="business">Business</option>
              <option value="other">Other</option>
            </select>
          </div>

          <FormInput
            label="Description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            required
          />
          <FormInput
            label="Acceptable Proofs (comma separated)"
            value={acceptableProofs}
            onChange={(e) => setAcceptableProofs(e.target.value)}
          />
          <FormInput
            label="Instructions"
            value={instructions}
            onChange={(e) => setInstructions(e.target.value)}
          />
          <FormInput
            label="Mapped Services (comma separated names)"
            value={services}
            onChange={(e) => setServices(e.target.value)}
            placeholder="PAN Card, Passport"
          />

          <div className="pt-3 flex items-center justify-end gap-2">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSaving}
              className="px-5 py-2.5 bg-teal hover:bg-teal-600 text-white font-bold text-xs rounded-xl shadow-md disabled:opacity-50"
            >
              {isSaving ? 'Saving...' : editingId ? 'Save Changes' : 'Create Document'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default AdminDocumentsPage;

