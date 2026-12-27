import React, { useState, useEffect } from 'react';
import {
  Layers,
  Plus,
  Search,
  Trash2,
  ExternalLink,
  Edit2,
  CheckCircle,
  FileCheck2
} from 'lucide-react';
import { GovernmentService, ServiceCategory } from '../../types';
import servicesService from '../../services/servicesService';
import LoadingSpinner from '../../components/LoadingSpinner';
import Modal from '../../components/Modal';
import FormInput from '../../components/FormInput';
import { useToast } from '../../context/ToastContext';

export const AdminServicesPage: React.FC = () => {
  const { success, error } = useToast();
  const [services, setServices] = useState<GovernmentService[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);

  // New Service Form State
  const [newTitle, setNewTitle] = useState('');
  const [newCode, setNewCode] = useState('');
  const [newCategory, setNewCategory] = useState<ServiceCategory>('identity');
  const [newShortDesc, setNewShortDesc] = useState('');
  const [newFee, setNewFee] = useState('');
  const [newProcessingTime, setNewProcessingTime] = useState('');
  const [newPortalUrl, setNewPortalUrl] = useState('');
  const [newPortalName, setNewPortalName] = useState('');
  const [newDocs, setNewDocs] = useState('Proof of Identity, Proof of Address');
  const [newEligibility, setNewEligibility] = useState('Indian Citizen aged 18+');

  const fetchServices = async () => {
    setIsLoading(true);
    try {
      const data = await servicesService.getAllServices();
      setServices(data);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchServices();
  }, []);

  const handleAddService = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) {
      error('Service title is required');
      return;
    }

    const created = await servicesService.createService({
      title: newTitle,
      code: newCode || `IN-GEN-${Date.now().toString().slice(-4)}`,
      category: newCategory,
      shortDescription: newShortDesc || 'Government service procedure and citizen guidance.',
      fullDescription: newShortDesc || 'Government service procedure and citizen guidance.',
      eligibility: newEligibility.split(',').map((s) => s.trim()),
      requiredDocuments: newDocs.split(',').map((s) => s.trim()),
      requiredDocumentsCount: newDocs.split(',').length,
      fee: newFee || 'Free of Cost',
      processingTime: newProcessingTime || '7 to 15 working days',
      officialPortalUrl: newPortalUrl || 'https://www.india.gov.in/',
      officialPortalName: newPortalName || 'National Portal of India',
      iconName: 'CreditCard',
      steps: [
        { stepNumber: 1, title: 'Online Registration', description: 'Fill applicant details on portal' },
        { stepNumber: 2, title: 'Verification & Delivery', description: 'Complete physical or digital e-KYC' },
      ],
      faqs: [{ question: 'Who can apply?', answer: newEligibility }],
    });

    setServices((prev) => [created, ...prev]);
    setIsModalOpen(false);
    success(`Service "${newTitle}" added to directory successfully!`);

    // Reset Form
    setNewTitle('');
    setNewCode('');
    setNewShortDesc('');
    setNewFee('');
    setNewProcessingTime('');
    setNewPortalUrl('');
    setNewPortalName('');
  };

  const handleDelete = async (id: string, title: string) => {
    if (window.confirm(`Are you sure you want to remove "${title}"?`)) {
      await servicesService.deleteService(id);
      setServices((prev) => prev.filter((s) => s.id !== id));
      success(`Service "${title}" was removed.`);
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
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white">
            Manage Government Services Catalog
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Publish verified citizen services, required documentation counts, and portal links.
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-teal hover:bg-teal-600 text-white text-xs font-bold shadow-sm transition-all active:scale-95 shrink-0"
        >
          <Plus className="w-4 h-4" />
          <span>Add New Service</span>
        </button>
      </div>

      {/* Filter / Search Bar */}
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

      {/* Services Table */}
      {isLoading ? (
        <LoadingSpinner message="Loading services directory..." />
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
                    <td className="py-3.5 px-4 text-right">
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

      {/* Add Service Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Add New Government Service"
        maxWidth="lg"
      >
        <form onSubmit={handleAddService} className="space-y-4">
          <FormInput
            label="Service Title"
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="e.g. Domicile / Nativity Certificate"
            required
          />

          <div className="grid grid-cols-2 gap-3">
            <FormInput
              label="Service Code"
              value={newCode}
              onChange={(e) => setNewCode(e.target.value)}
              placeholder="e.g. IN-REV-011"
            />
            <div className="space-y-1.5 text-left">
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                Category
              </label>
              <select
                value={newCategory}
                onChange={(e) => setNewCategory(e.target.value as ServiceCategory)}
                className="w-full py-2.5 px-3 rounded-xl border border-slate-200 dark:border-navy-700 bg-white dark:bg-navy-950 text-navy-900 dark:text-white text-xs outline-none focus:border-teal"
              >
                <option value="identity">Identity & Citizenship</option>
                <option value="certificates">Certificates & Legal</option>
                <option value="welfare">Welfare & Schemes</option>
                <option value="transport">Transport & Driving</option>
                <option value="business">Business & Taxes</option>
                <option value="education">Education & Jobs</option>
              </select>
            </div>
          </div>

          <FormInput
            label="Short Description"
            value={newShortDesc}
            onChange={(e) => setNewShortDesc(e.target.value)}
            placeholder="Brief explanation of service scope..."
          />

          <div className="grid grid-cols-2 gap-3">
            <FormInput
              label="Statutory Fee"
              value={newFee}
              onChange={(e) => setNewFee(e.target.value)}
              placeholder="e.g. ₹60 or Free"
            />
            <FormInput
              label="Processing Timeline"
              value={newProcessingTime}
              onChange={(e) => setNewProcessingTime(e.target.value)}
              placeholder="e.g. 7 to 15 working days"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <FormInput
              label="Portal Name"
              value={newPortalName}
              onChange={(e) => setNewPortalName(e.target.value)}
              placeholder="e.g. e-District State Portal"
            />
            <FormInput
              label="Official Portal URL"
              value={newPortalUrl}
              onChange={(e) => setNewPortalUrl(e.target.value)}
              placeholder="https://services.india.gov.in"
            />
          </div>

          <FormInput
            label="Required Documents (comma separated)"
            value={newDocs}
            onChange={(e) => setNewDocs(e.target.value)}
            placeholder="Aadhaar, Ration Card, Photo"
          />

          <FormInput
            label="Eligibility Criteria"
            value={newEligibility}
            onChange={(e) => setNewEligibility(e.target.value)}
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
              className="px-5 py-2.5 bg-teal hover:bg-teal-600 text-white font-bold text-xs rounded-xl shadow-md transition-all active:scale-95"
            >
              Create Service
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default AdminServicesPage;
