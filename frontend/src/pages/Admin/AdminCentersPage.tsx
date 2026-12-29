import React, { useEffect, useState } from 'react';
import { Plus, Search, Trash2, Edit2 } from 'lucide-react';
import { getApiErrorMessage } from '../../api/client';
import centersService from '../../services/centersService';
import { CenterType, ServiceCenter } from '../../types';
import LoadingSpinner from '../../components/LoadingSpinner';
import ErrorState from '../../components/ErrorState';
import EmptyState from '../../components/EmptyState';
import Modal from '../../components/Modal';
import FormInput from '../../components/FormInput';
import { useToast } from '../../context/ToastContext';

export const AdminCentersPage: React.FC = () => {
  const { success, error: showError } = useToast();
  const [centers, setCenters] = useState<ServiceCenter[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);

  const [name, setName] = useState('');
  const [type, setType] = useState<CenterType>('csc');
  const [address, setAddress] = useState('');
  const [city, setCity] = useState('');
  const [state, setState] = useState('Tamil Nadu');
  const [pincode, setPincode] = useState('');
  const [phone, setPhone] = useState('');
  const [openingHours, setOpeningHours] = useState('09:30 AM - 05:30 PM');
  const [lat, setLat] = useState('13.0827');
  const [lng, setLng] = useState('80.2707');

  const fetchCenters = async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const data = await centersService.getAllCenters();
      setCenters(data);
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load service centers.'));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchCenters();
  }, []);

  const openCreateModal = () => {
    setEditingId(null);
    setName('');
    setType('csc');
    setAddress('');
    setCity('');
    setState('Tamil Nadu');
    setPincode('');
    setPhone('');
    setOpeningHours('09:30 AM - 05:30 PM');
    setLat('13.0827');
    setLng('80.2707');
    setIsModalOpen(true);
  };

  const openEditModal = (center: ServiceCenter) => {
    setEditingId(center.id);
    setName(center.name);
    setType(center.type);
    setAddress(center.address);
    setCity(center.city);
    setState(center.state);
    setPincode(center.pincode);
    setPhone(center.phone || '');
    setOpeningHours(center.openingHours || '');
    setLat(String(center.lat));
    setLng(String(center.lng));
    setIsModalOpen(true);
  };

  const handleSaveCenter = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !address.trim() || !city.trim()) {
      showError('Please fill in center name, address, and city.');
      return;
    }
    const parsedLat = parseFloat(lat);
    const parsedLng = parseFloat(lng);
    if (Number.isNaN(parsedLat) || Number.isNaN(parsedLng)) {
      showError('Valid numeric latitude and longitude coordinates are required.');
      return;
    }

    setIsSaving(true);
    try {
      if (editingId) {
        const updated = await centersService.updateCenter(editingId, {
          name: name.trim(),
          type,
          address: address.trim(),
          city: city.trim(),
          state: state.trim(),
          pincode: pincode.trim() || '600001',
          lat: parsedLat,
          lng: parsedLng,
          phone: phone.trim() || '+91 44 2400 0000',
          openingHours: openingHours.trim(),
        });
        setCenters((prev) => prev.map((c) => (c.id === editingId ? updated : c)));
        success(`Center "${updated.name}" updated.`);
      } else {
        const created = await centersService.addCenter({
          name: name.trim(),
          type,
          address: address.trim(),
          city: city.trim(),
          state: state.trim(),
          pincode: pincode.trim() || '600001',
          lat: parsedLat,
          lng: parsedLng,
          phone: phone.trim() || '+91 44 2400 0000',
          openingHours: openingHours.trim(),
          workingDays: 'Monday to Friday',
          servicesOffered: ['Aadhaar Enrolment', 'Certificate Issuance'],
        });
        setCenters((prev) => [created, ...prev]);
        success(`Center "${created.name}" registered in PostgreSQL.`);
      }
      setIsModalOpen(false);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to save service center.'));
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (id: string, centerName: string) => {
    if (!window.confirm(`Delete "${centerName}" from the verified centers registry?`)) return;
    try {
      await centersService.deleteCenter(id);
      setCenters((prev) => prev.filter((c) => c.id !== id));
      success(`Center "${centerName}" deleted.`);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to delete service center.'));
    }
  };

  const filteredCenters = centers.filter(
    (c) =>
      c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.city.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.type.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white">
            Physical Service Centers Registry
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Maintain verified Aadhaar Seva Kendras, CSCs, and state e-governance kiosks.
          </p>
        </div>

        <button
          onClick={openCreateModal}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-teal hover:bg-teal-600 text-white text-xs font-bold shadow-sm transition-all active:scale-95 shrink-0"
        >
          <Plus className="w-4 h-4" />
          <span>Add Service Center</span>
        </button>
      </div>

      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Filter centers by city, name, or type..."
          className="w-full pl-10 pr-4 py-2 rounded-xl text-xs bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 outline-none focus:border-teal"
        />
      </div>

      {isLoading ? (
        <LoadingSpinner message="Loading center locations..." />
      ) : loadError ? (
        <ErrorState title="Could Not Load Centers" message={loadError} onRetry={fetchCenters} />
      ) : filteredCenters.length === 0 ? (
        <EmptyState title="No centers found" message="No service centers match your filter." />
      ) : (
        <div className="bg-white dark:bg-navy-900 rounded-2xl border border-slate-200 dark:border-navy-700 shadow-civic overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-navy-800/60 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-100 dark:border-navy-800">
                <tr>
                  <th className="py-3.5 px-4">Center Details</th>
                  <th className="py-3.5 px-4">Type</th>
                  <th className="py-3.5 px-4">Location</th>
                  <th className="py-3.5 px-4">Contact &amp; Hours</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-navy-800 font-medium text-navy-900 dark:text-slate-200">
                {filteredCenters.map((center) => (
                  <tr key={center.id} className="hover:bg-slate-50/50 dark:hover:bg-navy-800/40 transition-colors">
                    <td className="py-3.5 px-4">
                      <div className="font-bold">{center.name}</div>
                      <div className="text-[10px] text-slate-400 truncate max-w-xs">{center.address}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-navy-100 dark:bg-navy-800 text-navy-800 dark:text-navy-200">
                        {center.type.toUpperCase()}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <div>{center.city}, {center.state}</div>
                      <div className="text-[10px] text-slate-400">PIN: {center.pincode}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <div>{center.phone}</div>
                      <div className="text-[10px] text-slate-400">{center.openingHours}</div>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-1">
                      <button
                        onClick={() => openEditModal(center)}
                        className="p-1.5 text-slate-400 hover:text-teal rounded-lg hover:bg-teal-50 dark:hover:bg-teal-950/40 transition-colors"
                        title="Edit center"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(center.id, center.name)}
                        className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
                        title="Delete center"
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
        title={editingId ? 'Edit Service Center' : 'Register Verified Service Center'}
        maxWidth="lg"
      >
        <form onSubmit={handleSaveCenter} className="space-y-4">
          <FormInput
            label="Center Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Aadhaar Seva Kendra - Anna Nagar"
            required
          />

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5 text-left">
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                Center Type
              </label>
              <select
                value={type}
                onChange={(e) => setType(e.target.value as CenterType)}
                className="w-full py-2.5 px-3 rounded-xl border border-slate-200 dark:border-navy-700 bg-white dark:bg-navy-950 text-navy-900 dark:text-white text-xs outline-none focus:border-teal"
              >
                <option value="csc">Common Service Centre (CSC)</option>
                <option value="aadhaar">Aadhaar Seva Kendra</option>
                <option value="passport">Passport Seva Kendra</option>
                <option value="eseva">e-Sevai / Meeseva Center</option>
                <option value="taluk">Taluk / Tehsil Office</option>
              </select>
            </div>

            <FormInput
              label="Contact Phone"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="+91 44 2400 0000"
            />
          </div>

          <FormInput
            label="Street Address"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            placeholder="Door No, Street Name, Landmark"
            required
          />

          <div className="grid grid-cols-3 gap-3">
            <FormInput
              label="City"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="e.g. Chennai"
              required
            />
            <FormInput
              label="State"
              value={state}
              onChange={(e) => setState(e.target.value)}
              placeholder="e.g. Tamil Nadu"
              required
            />
            <FormInput
              label="Pin Code"
              value={pincode}
              onChange={(e) => setPincode(e.target.value)}
              placeholder="600001"
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <FormInput
              label="Latitude Coordinates"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              placeholder="13.0827"
              required
            />
            <FormInput
              label="Longitude Coordinates"
              value={lng}
              onChange={(e) => setLng(e.target.value)}
              placeholder="80.2707"
              required
            />
          </div>

          <FormInput
            label="Opening Hours"
            value={openingHours}
            onChange={(e) => setOpeningHours(e.target.value)}
            placeholder="09:30 AM - 05:30 PM"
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
              {isSaving ? 'Saving...' : editingId ? 'Save Changes' : 'Register Center'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default AdminCentersPage;
