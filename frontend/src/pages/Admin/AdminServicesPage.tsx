import React, { useEffect, useState } from 'react';
import { Plus, Search, Trash2, ExternalLink, Edit2 } from 'lucide-react';
import { getApiErrorMessage } from '../../api/client';
import servicesService from '../../services/servicesService';
import { GovernmentService, ServiceCategory } from '../../types';
import LoadingSpinner from '../../components/LoadingSpinner';
import ErrorState from '../../components/ErrorState';
import EmptyState from '../../components/EmptyState';
import Modal from '../../components/Modal';
import FormInput from '../../components/FormInput';
import { useToast } from '../../context/ToastContext';

export const AdminServicesPage: React.FC = () => {
  const { success, error: showError } = useToast();
  const [services, setServices] = useState<GovernmentService[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);

  const [title, setTitle] = useState('');
  const [code, setCode] = useState('');
  const [category, setCategory] = useState<ServiceCategory>('identity');
  const [shortDesc, setShortDesc] = useState('');
  const [fee, setFee] = useState('');
  const [processingTime, setProcessingTime] = useState('');
  const [portalUrl, setPortalUrl] = useState('');
  const [portalName, setPortalName] = useState('');
  const [docs, setDocs] = useState('Proof of Identity, Proof of Address');
  const [eligibility, setEligibility] = useState('Indian Citizen aged 18+');

  const fetchServices = async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const data = await servicesService.getAllServices({ activeOnly: false, limit: 100 });
      setServices(data);
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load government services.'));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchServices();
  }, []);

  const openCreateModal = () => {
    setEditingId(null);
    setTitle('');
    setCode('');
    setCategory('identity');
    setShortDesc('');
    setFee('');
    setProcessingTime('');
    setPortalUrl('');
    setPortalName('');
    setDocs('Proof of Identity, Proof of Address');
    setEligibility('Indian Citizen aged 18+');
    setIsModalOpen(true);
  };

  const openEditModal = (srv: GovernmentService) => {
    setEditingId(srv.id);
    setTitle(srv.title);
    setCode(srv.code);
    setCategory(srv.category);
    setShortDesc(srv.shortDescription);
    setFee(srv.fee);
    setProcessingTime(srv.processingTime);
    setPortalUrl(srv.officialPortalUrl);
    setPortalName(srv.officialPortalName);
    setDocs(srv.requiredDocuments.join(', '));
    setEligibility(srv.eligibility.join(', '));
    setIsModalOpen(true);
  };

  const handleSaveService = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      showError('Service title is required.');
      return;
    }

    const reqDocs = docs
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const reqElig = eligibility
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    setIsSaving(true);
    try {
      if (editingId) {
        const updated = await servicesService.updateService(editingId, {
          title: title.trim(),
          code: code.trim() || undefined,
          category,
          shortDescription: shortDesc.trim(),
          fullDescription: shortDesc.trim(),
          eligibility: reqElig,
          requiredDocuments: reqDocs,
          requiredDocumentsCount: reqDocs.length,
          fee: fee.trim() || 'Free of Cost',
          processingTime: processingTime.trim() || '7 to 15 working days',
          officialPortalUrl: portalUrl.trim() || 'https://www.india.gov.in/',
          officialPortalName: portalName.trim() || 'National Portal of India',
        });
        setServices((prev) => prev.map((s) => (s.id === editingId ? updated : s)));
        success(`Service "${updated.title}" updated in PostgreSQL.`);
      } else {
        const created = await servicesService.createService({
          title: title.trim(),
          code: code.trim() || `IN-GEN-${Date.now().toString().slice(-4)}`,
          category,
          shortDescription:
            shortDesc.trim() || 'Government service procedure and citizen guidance.',
          fullDescription:
            shortDesc.trim() || 'Government service procedure and citizen guidance.',
          eligibility: reqElig,
          requiredDocuments: reqDocs,
          requiredDocumentsCount: reqDocs.length,
          fee: fee.trim() || 'Free of Cost',
          processingTime: processingTime.trim() || '7 to 15 working days',
          officialPortalUrl: portalUrl.trim() || 'https://www.india.gov.in/',
          officialPortalName: portalName.trim() || 'National Portal of India',
          iconName: 'CreditCard',
          steps: [
            {
              stepNumber: 1,
              title: 'Online Registration',
              description: 'Fill applicant details on official portal',
            },
            {
              stepNumber: 2,
              title: 'Verification & Delivery',
              description: 'Complete digital or in-person verification',
            },
          ],
          faqs: [{ question: 'Who can apply?', answer: reqElig.join(', ') || 'Eligible citizens' }],
        });
        setServices((prev) => [created, ...prev]);
        success(`Service "${created.title}" persisted successfully!`);
      }
      setIsModalOpen(false);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to save service changes.'));
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (id: string, serviceTitle: string) => {
    if (!window.confirm(`Are you sure you want to delete "${serviceTitle}"?`)) return;
    try {
      await servicesService.deleteService(id);
      setServices((prev) => prev.filter((s) => s.id !== id));
      success(`Service "${serviceTitle}" deleted.`);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to delete service.'));
    }
  };

  const filteredServices = services.filter(
    (s) =>
      s.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.code.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white">
            Manage Government Services Catalog
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Create, edit, or remove verified public service entries persisted in PostgreSQL.
          </p>
        </div>

        <button
          onClick={openCreateModal}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-teal hover:bg-teal-600 text-white text-xs font-bold shadow-sm transition-all active:scale-95 shrink-0"
        >
          <Plus className="w-4 h-4" />
          <span>Add New Service</span>
        </button>
      </div>

      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Filter catalog by name, code, or category..."
          className="w-full pl-10 pr-4 py-2 rounded-xl text-xs bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 outline-none focus:border-teal"
        />
      </div>

      {isLoading ? (
        <LoadingSpinner message="Loading services directory..." />
      ) : loadError ? (
        <ErrorState title="Could Not Load Services" message={loadError} onRetry={fetchServices} />
      ) : filteredServices.length === 0 ? (
        <EmptyState
          title="No services found"
          message="No services match your filter criteria."
        />
      ) : (
        <div className="bg-white dark:bg-navy-900 rounded-2xl border border-slate-200 dark:border-navy-700 shadow-civic overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-navy-800/60 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-100 dark:border-navy-800">
                <tr>
                  <th className="py-3.5 px-4">Service Name</th>
                  <th className="py-3.5 px-4">Category</th>
                  <th className="py-3.5 px-4">Fee / Timeline</th>
                  <th className="py-3.5 px-4">Official Portal</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-navy-800 font-medium text-navy-900 dark:text-slate-200">
                {filteredServices.map((service) => (
                  <tr key={service.id} className="hover:bg-slate-50/50 dark:hover:bg-navy-800/40 transition-colors">
                    <td className="py-3.5 px-4">
                      <div className="font-bold">{service.title}</div>
                      <div className="text-[10px] text-slate-400 font-mono">{service.code}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 border border-teal-200">
                        {service.category}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <div>{service.fee}</div>
                      <div className="text-[10px] text-slate-400">{service.processingTime}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <a
                        href={service.officialPortalUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-teal hover:underline text-[11px]"
                      >
                        <span>{service.officialPortalName}</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-1">
                      <button
                        onClick={() => openEditModal(service)}
                        className="p-1.5 text-slate-400 hover:text-teal rounded-lg hover:bg-teal-50 dark:hover:bg-teal-950/40 transition-colors"
                        title="Edit service"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(service.id, service.title)}
                        className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
                        title="Delete service"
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
        title={editingId ? 'Edit Government Service' : 'Add New Government Service'}
        maxWidth="lg"
      >
        <form onSubmit={handleSaveService} className="space-y-4">
          <FormInput
            label="Service Title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Domicile / Nativity Certificate"
            required
          />

          <div className="grid grid-cols-2 gap-3">
            <FormInput
              label="Service Code"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="e.g. IN-REV-011"
            />
            <div className="space-y-1.5 text-left">
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                Category
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as ServiceCategory)}
                className="w-full py-2.5 px-3 rounded-xl border border-slate-200 dark:border-navy-700 bg-white dark:bg-navy-950 text-navy-900 dark:text-white text-xs outline-none focus:border-teal"
              >
                <option value="identity">Identity &amp; Citizenship</option>
                <option value="certificates">Certificates &amp; Legal</option>
                <option value="welfare">Welfare &amp; Schemes</option>
                <option value="transport">Transport &amp; Driving</option>
                <option value="business">Business &amp; Taxes</option>
                <option value="education">Education &amp; Jobs</option>
              </select>
            </div>
          </div>

          <FormInput
            label="Short Description"
            value={shortDesc}
            onChange={(e) => setShortDesc(e.target.value)}
            placeholder="Brief explanation of service scope..."
            required
          />

          <div className="grid grid-cols-2 gap-3">
            <FormInput
              label="Statutory Fee"
              value={fee}
              onChange={(e) => setFee(e.target.value)}
              placeholder="e.g. ₹60 or Free"
            />
            <FormInput
              label="Processing Timeline"
              value={processingTime}
              onChange={(e) => setProcessingTime(e.target.value)}
              placeholder="e.g. 7 to 15 working days"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <FormInput
              label="Portal Name"
              value={portalName}
              onChange={(e) => setPortalName(e.target.value)}
              placeholder="e.g. e-District State Portal"
            />
            <FormInput
              label="Official Portal URL"
              value={portalUrl}
              onChange={(e) => setPortalUrl(e.target.value)}
              placeholder="https://services.india.gov.in"
            />
          </div>

          <FormInput
            label="Required Documents (comma separated)"
            value={docs}
            onChange={(e) => setDocs(e.target.value)}
            placeholder="Aadhaar, Ration Card, Photo"
          />

          <FormInput
            label="Eligibility Criteria"
            value={eligibility}
            onChange={(e) => setEligibility(e.target.value)}
            placeholder="Resident of State for 5+ years"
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
              className="px-5 py-2.5 bg-teal hover:bg-teal-600 text-white font-bold text-xs rounded-xl shadow-md transition-all active:scale-95 disabled:opacity-50"
            >
              {isSaving ? 'Saving...' : editingId ? 'Save Changes' : 'Create Service'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default AdminServicesPage;
