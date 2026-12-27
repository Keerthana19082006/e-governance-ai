import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ChevronRight, ArrowLeft } from 'lucide-react';
import ServiceDetails from '../../components/ServiceDetails';
import LoadingSpinner from '../../components/LoadingSpinner';
import ErrorState from '../../components/ErrorState';
import servicesService from '../../services/servicesService';
import { GovernmentService } from '../../types';

export const ServiceDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [service, setService] = useState<GovernmentService | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isError, setIsError] = useState(false);

  useEffect(() => {
    const fetchService = async () => {
      if (!id) return;
      setIsLoading(true);
      setIsError(false);
      try {
        const data = await servicesService.getServiceById(id);
        if (data) {
          setService(data);
        } else {
          setIsError(true);
        }
      } catch {
        setIsError(true);
      } finally {
        setIsLoading(false);
      }
    };

    fetchService();
  }, [id]);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 lg:py-12 space-y-6">
      {/* Breadcrumb Navigation */}
      <nav className="flex items-center gap-2 text-xs font-semibold text-slate-500 dark:text-slate-400">
        <Link to="/" className="hover:text-teal transition-colors">
          Home
        </Link>
        <ChevronRight className="w-3.5 h-3.5" />
        <Link to="/services" className="hover:text-teal transition-colors">
          Services
        </Link>
        <ChevronRight className="w-3.5 h-3.5" />
        <span className="text-navy-900 dark:text-white font-bold truncate max-w-xs">
          {service ? service.title : 'Service Details'}
        </span>
      </nav>

      {/* Back button */}
      <div>
        <Link
          to="/services"
          className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-500 hover:text-teal transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Directory</span>
        </Link>
      </div>

      {isLoading ? (
        <LoadingSpinner message="Retrieving gazetted service guidelines..." />
      ) : isError || !service ? (
        <ErrorState
          title="Service Not Found"
          message="We could not find the requested government service. It may have been relocated or updated."
        />
      ) : (
        <ServiceDetails service={service} />
      )}
    </div>
  );
};

export default ServiceDetailPage;
