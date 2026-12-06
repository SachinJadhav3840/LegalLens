import { Shield, Lock, Cpu, Zap, FileCheck, Users } from 'lucide-react';

const Footer = () => {
  return (
    <footer className="mt-8 sm:mt-16 border-t border-white/60 bg-white/60 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-3 sm:px-4 py-6 sm:py-10">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 sm:gap-8">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2 mb-3">
              <div className="h-8 w-8 sm:h-9 sm:w-9 rounded-xl bg-gradient-to-br from-primary-blue to-teal flex items-center justify-center">
                <Shield className="h-4 w-4 sm:h-5 sm:w-5 text-white" />
              </div>
              <span className="text-base sm:text-lg font-bold text-primary-navy">LegalLens</span>
            </div>
            <p className="text-xs sm:text-sm text-gray-600 max-w-md">
              AI-assisted compliance checking for packaged commodities under the
              Legal Metrology Act, 2009. Designed as a decision-support tool —
              final enforcement decisions remain with authorised officers.
            </p>
            <div className="flex flex-wrap items-center gap-2 sm:gap-4 mt-4 text-[10px] sm:text-xs text-gray-500">
              <span className="inline-flex items-center gap-1">
                <Lock className="h-3 w-3" /> Secure
              </span>
              <span className="inline-flex items-center gap-1">
                <Cpu className="h-3 w-3" /> AI-powered
              </span>
              <span className="inline-flex items-center gap-1">
                <Zap className="h-3 w-3" /> Real-time
              </span>
            </div>
          </div>

          <div>
            <h4 className="text-xs sm:text-sm font-semibold text-primary-navy mb-3">Legal References</h4>
            <ul className="space-y-1.5 sm:space-y-2 text-xs sm:text-sm text-gray-600">
              <li>Legal Metrology Act, 2009</li>
              <li>Packaged Commodities Rules, 2011</li>
              <li>Rule 6 — Mandatory Declarations</li>
              <li>Rule 7 — Font Size (Table-II)</li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs sm:text-sm font-semibold text-primary-navy mb-3">System Capabilities</h4>
            <ul className="space-y-1.5 sm:space-y-2 text-xs sm:text-sm text-gray-600">
              <li className="flex items-center gap-2">
                <Cpu className="h-3.5 w-3.5 text-teal shrink-0" /> OCR &amp; declaration extraction
              </li>
              <li className="flex items-center gap-2">
                <FileCheck className="h-3.5 w-3.5 text-teal shrink-0" /> Rule engine v1.0
              </li>
              <li className="flex items-center gap-2">
                <Zap className="h-3.5 w-3.5 text-teal shrink-0" /> Annotated evidence
              </li>
              <li className="flex items-center gap-2">
                <Users className="h-3.5 w-3.5 text-teal shrink-0" /> Officer-in-the-loop
              </li>
            </ul>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;