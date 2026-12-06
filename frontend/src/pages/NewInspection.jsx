
import { useEffect, useState } from 'react';
import {
  ArrowLeft,
  Upload,
  Scan,
  CheckCircle,
  AlertCircle,
  Loader2,
  XCircle,
  HelpCircle,
  Download,
} from 'lucide-react';

import {
  uploadImage,
  analyzeImage,
  saveInspection,
} from '../services/api';


const StatusBadge = ({ status }) => {
  const map = {
    PASS: {
      bg: 'bg-green-100',
      text: 'text-green-700',
      Icon: CheckCircle,
    },
    REVIEW: {
      bg: 'bg-yellow-100',
      text: 'text-yellow-700',
      Icon: HelpCircle,
    },
    VIOLATION: {
      bg: 'bg-red-100',
      text: 'text-red-700',
      Icon: XCircle,
    },
    NOT_APPLICABLE: {
      bg: 'bg-gray-100',
      text: 'text-gray-600',
      Icon: HelpCircle,
    },
  };

  const cfg = map[status] || map.REVIEW;
  const { Icon } = cfg;

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] sm:text-xs font-medium ${cfg.bg} ${cfg.text}`}
    >
      <Icon className="h-3 w-3 mr-1" />
      {status || 'REVIEW'}
    </span>
  );
};


const NewInspection = ({ onBack }) => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [error, setError] = useState(null);
  const [saveWarning, setSaveWarning] = useState(null);
  const [step, setStep] = useState('upload');
  const [category, setCategory] = useState('Food');
  const [productName, setProductName] = useState('');

  useEffect(() => {
    return () => {
      if (preview) {
        URL.revokeObjectURL(preview);
      }
    };
  }, [preview]);


  const getErrorMessage = (err, fallback) => {
    return (
      err?.response?.data?.detail ||
      err?.response?.data?.message ||
      err?.message ||
      fallback
    );
  };


  const handleFileChange = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    const allowedTypes = [
      'image/jpeg',
      'image/png',
      'image/webp',
    ];

    if (!allowedTypes.includes(file.type)) {
      setError('Please select a JPG, PNG or WEBP image.');
      event.target.value = '';
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError('Image size must be less than 10 MB.');
      event.target.value = '';
      return;
    }

    setSelectedFile(file);
    setPreview(URL.createObjectURL(file));
    setError(null);
    setSaveWarning(null);
    setUploadResult(null);
    setAnalysisResult(null);
    setStep('upload');
  };


  const handleUpload = async () => {
    if (!selectedFile) {
      setError('Please select an image first.');
      return;
    }

    setUploading(true);
    setError(null);
    setSaveWarning(null);

    try {
      // Step 1: Upload image
      setStep('uploading');

      const result = await uploadImage(selectedFile);

      if (!result?.file_path) {
        throw new Error(
          'Upload succeeded but the server did not return an image path.'
        );
      }

      setUploadResult(result);

      // Step 2: Analyze uploaded image
      await handleAnalyze(result.file_path);

    } catch (err) {
      console.error('Image upload error:', err);

      setError(
        getErrorMessage(err, 'Image upload failed. Please try again.')
      );

      setStep('upload');
    } finally {
      setUploading(false);
    }
  };


  const handleAnalyze = async (imagePath) => {
    setStep('analyzing');
    setError(null);

    let result;

    try {
      // Step 1: Run OCR and compliance analysis
      result = await analyzeImage(imagePath, category);

      if (!result) {
        throw new Error('The analysis server returned an empty response.');
      }

      setAnalysisResult(result);
      setStep('results');

    } catch (err) {
      console.error('Image analysis error:', err);

      setError(
        getErrorMessage(err, 'Image analysis failed. Please try again.')
      );

      setStep('uploaded');
      return;
    }

    // Step 2: Save inspection separately.
    // A dashboard save failure must not hide successful analysis.
    try {
      const findings = result.compliance?.findings || [];

      await saveInspection({
        product_category: category,
        product_name: productName || selectedFile?.name || 'Untitled',
        overall_status:
          result.compliance?.overall_status || 'REVIEW',
        compliance_score:
          result.compliance?.compliance_score || 0,
        image_path: imagePath,
        annotated_image_url:
          result.annotated_image_url || null,
        ocr_results: result.ocr_results || [],
        violations: findings.filter(
          (finding) => finding.status === 'VIOLATION'
        ),
        declarations: result.declarations || {},
        compliance: result.compliance || {},
      });

    } catch (err) {
      console.error('Inspection save error:', err);

      setSaveWarning(
        'Analysis completed successfully, but the inspection could not be saved to the dashboard. ' +
        getErrorMessage(err, 'Please try again later.')
      );
    }
  };


  const handleClear = () => {
    setSelectedFile(null);
    setPreview(null);
    setUploadResult(null);
    setAnalysisResult(null);
    setError(null);
    setSaveWarning(null);
    setStep('upload');
    setProductName('');
  };


  const getQualityColor = (status) => {
    switch (status) {
      case 'good':
        return 'text-green-600 bg-green-50 border-green-200';

      case 'acceptable':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200';

      case 'poor':
        return 'text-red-600 bg-red-50 border-red-200';

      default:
        return 'text-gray-600 bg-gray-50 border-gray-200';
    }
  };


  return (
    <div className="max-w-7xl mx-auto">

      {/* Header */}
      <div className="flex items-center mb-4 sm:mb-6">
        <button
          onClick={onBack}
          className="mr-3 sm:mr-4 h-9 w-9 sm:h-10 sm:w-10 rounded-xl bg-white/70 backdrop-blur border border-white shadow-sm flex items-center justify-center hover:-translate-x-0.5 hover:shadow-md transition-all"
        >
          <ArrowLeft className="h-4 w-4 sm:h-5 sm:w-5 text-primary-navy" />
        </button>

        <h2 className="text-lg sm:text-2xl font-bold text-primary-navy">
          New Inspection
        </h2>
      </div>


      {/* Product Details */}
      <div className="card mb-4 sm:mb-6 p-4 sm:p-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 sm:gap-4">

          <div>
            <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">
              Product Name
            </label>

            <input
              type="text"
              className="input-field text-sm"
              placeholder="e.g., ABC Tomato Ketchup"
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
            />
          </div>

          <div>
            <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">
              Product Category
            </label>

            <select
              className="input-field text-sm"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option>Food</option>
              <option>Cosmetics</option>
              <option>Electronics</option>
              <option>Pharmaceuticals</option>
              <option>Other</option>
            </select>
          </div>

        </div>
      </div>


      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6">

        {/* Upload Section */}
        <div className="card lg:col-span-1 p-4 sm:p-6">

          <h3 className="text-base sm:text-lg font-semibold text-primary-navy mb-3 sm:mb-4 flex items-center">
            <Upload className="h-4 w-4 sm:h-5 sm:w-5 mr-2" />
            Upload Image
          </h3>

          <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 text-center">

            {!preview ? (
              <div>
                <div className="text-4xl sm:text-5xl mb-2">
                  📷
                </div>

                <label className="btn-primary inline-block mt-2 cursor-pointer text-sm">
                  Choose File

                  <input
                    type="file"
                    className="hidden"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={handleFileChange}
                    disabled={uploading}
                  />
                </label>

                <p className="text-[10px] sm:text-xs text-gray-500 mt-2">
                  JPG, PNG, WEBP · Max 10 MB
                </p>
              </div>
            ) : (
              <div className="relative">

                <img
                  src={preview}
                  alt="Product preview"
                  className="max-h-56 mx-auto rounded-lg"
                />

                <button
                  onClick={handleClear}
                  disabled={uploading}
                  className="absolute top-2 right-2 bg-red-500 text-white rounded-full p-1 hover:bg-red-600"
                >
                  ✕
                </button>

              </div>
            )}

          </div>


          {selectedFile && !analysisResult && (
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="btn-primary w-full mt-4 flex items-center justify-center text-sm disabled:opacity-60"
            >
              {uploading ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  {step === 'analyzing'
                    ? 'Analyzing...'
                    : 'Uploading...'}
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4 mr-2" />
                  Upload & Analyze
                </>
              )}
            </button>
          )}


          {analysisResult && (
            <button
              onClick={handleClear}
              className="btn-primary w-full mt-4 text-sm"
            >
              Start New Inspection
            </button>
          )}


          {error && (
            <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg text-xs text-red-700">
              <AlertCircle className="h-4 w-4 inline mr-1" />
              {error}
            </div>
          )}


          {saveWarning && (
            <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg text-xs text-yellow-800">
              <AlertCircle className="h-4 w-4 inline mr-1" />
              {saveWarning}
            </div>
          )}

        </div>


        {/* Analysis Section */}
        <div className="card lg:col-span-2 p-4 sm:p-6">

          <h3 className="text-base sm:text-lg font-semibold text-primary-navy mb-3 sm:mb-4 flex items-center">
            <Scan className="h-4 w-4 sm:h-5 sm:w-5 mr-2" />
            Analysis
          </h3>


          {step === 'analyzing' && (
            <div className="text-center py-8 sm:py-12">

              <Loader2 className="h-10 w-10 sm:h-12 sm:w-12 mx-auto text-primary-blue animate-spin mb-4" />

              <p className="text-gray-600 text-sm">
                Running OCR, rule engine, and annotation...
              </p>

              <p className="text-xs text-gray-400 mt-2">
                This may take some time, especially on the first request.
              </p>

            </div>
          )}


          {step === 'uploading' && (
            <div className="text-center py-8 sm:py-12">
              <Loader2 className="h-10 w-10 mx-auto animate-spin text-primary-blue mb-4" />

              <p className="text-gray-600 text-sm">
                Uploading your image...
              </p>
            </div>
          )}


          {step !== 'analyzing' &&
            step !== 'uploading' &&
            !analysisResult && (
              <div className="text-center py-8 sm:py-12 text-gray-500">
                <div className="text-4xl sm:text-5xl mb-3">
                  🔍
                </div>

                <p className="text-sm">
                  Upload an image to start
                </p>
              </div>
            )}


          {analysisResult && (
            <div className="space-y-4 sm:space-y-6">

              {/* Annotated Image */}
              {analysisResult.annotated_image_url && (
                <div>

                  <div className="flex items-center justify-between mb-2">

                    <h4 className="font-semibold text-gray-700 text-sm sm:text-base">
                      Annotated Image
                    </h4>

                    <a
                      href={analysisResult.annotated_image_url}
                      download
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[11px] sm:text-xs text-primary-blue hover:underline inline-flex items-center gap-1"
                    >
                      <Download className="h-3 w-3" />
                      Download
                    </a>

                  </div>

                  <img
                    src={analysisResult.annotated_image_url}
                    alt="Annotated product"
                    className="w-full rounded-lg border border-gray-200"
                    onError={(e) => {
                      e.currentTarget.style.display = 'none';
                    }}
                  />

                </div>
              )}


              {/* Image Quality */}
              <div className="p-3 rounded-lg border border-gray-200">

                <div className="flex items-center justify-between gap-2 flex-wrap">

                  <span className="font-semibold text-xs sm:text-sm text-gray-600">
                    Image Quality
                  </span>

                  <span
                    className={`px-2 py-0.5 rounded-full text-[10px] sm:text-xs ${getQualityColor(analysisResult.quality?.status)}`}
                  >
                    {analysisResult.quality?.quality_score}% — {analysisResult.quality?.status?.toUpperCase()}
                  </span>

                </div>

                <p className="text-[11px] sm:text-xs text-gray-500 mt-1">
                  {analysisResult.quality?.recommendation}
                </p>

              </div>


              {/* Compliance Findings */}
              <div>

                <div className="flex items-center justify-between mb-3 flex-wrap gap-2">

                  <h4 className="font-semibold text-gray-700 text-sm sm:text-base">
                    Compliance Findings
                  </h4>

                  <span
                    className={`px-2.5 sm:px-3 py-1 rounded-full text-xs sm:text-sm font-semibold ${
                      analysisResult.compliance?.overall_status === 'PASS'
                        ? 'bg-green-100 text-green-700'
                        : analysisResult.compliance?.overall_status === 'VIOLATION'
                          ? 'bg-red-100 text-red-700'
                          : 'bg-yellow-100 text-yellow-700'
                    }`}
                  >
                    {analysisResult.compliance?.overall_status} • {analysisResult.compliance?.compliance_score}%
                  </span>

                </div>


                <div className="space-y-2">

                  {(analysisResult.compliance?.findings || []).map(
                    (finding, index) => (
                      <div
                        key={finding.rule_id || index}
                        className="flex items-start justify-between p-2 bg-gray-50 rounded border border-gray-100 gap-2"
                      >

                        <div className="flex-1 min-w-0">

                          <div className="flex items-center gap-2 flex-wrap">

                            <span className="font-medium text-xs sm:text-sm">
                              {finding.rule_name}
                            </span>

                            <span className="text-[10px] sm:text-xs text-gray-400">
                              {finding.legal_reference}
                            </span>

                          </div>

                          {finding.reason && (
                            <p className="text-[10px] sm:text-xs text-gray-500 mt-0.5">
                              {finding.reason}
                            </p>
                          )}

                        </div>

                        <StatusBadge status={finding.status} />

                      </div>
                    )
                  )}

                </div>

              </div>


              {/* Detected Declarations */}
              <div>

                <h4 className="font-semibold text-gray-700 mb-2 text-sm sm:text-base">
                  Detected Declarations
                </h4>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs sm:text-sm">

                  <DeclarationRow
                    label="MRP"
                    value={fmtMrp(analysisResult.declarations?.mrp)}
                  />

                  <DeclarationRow
                    label="Net Quantity"
                    value={fmtQty(analysisResult.declarations?.net_quantity)}
                  />

                  <DeclarationRow
                    label="Manufacturer"
                    value={analysisResult.declarations?.manufacturer?.value}
                  />

                  <DeclarationRow
                    label="Packer"
                    value={analysisResult.declarations?.packer?.value}
                  />

                  <DeclarationRow
                    label="Importer"
                    value={analysisResult.declarations?.importer?.value}
                  />

                  <DeclarationRow
                    label="Generic Name"
                    value={analysisResult.declarations?.generic_name?.value}
                  />

                  <DeclarationRow
                    label="Packing Date"
                    value={analysisResult.declarations?.packing_date?.value}
                  />

                  <DeclarationRow
                    label="Country of Origin"
                    value={analysisResult.declarations?.country_of_origin?.value}
                  />

                  <DeclarationRow
                    label="Consumer Email"
                    value={analysisResult.declarations?.consumer_care?.email}
                  />

                  <DeclarationRow
                    label="Consumer Phone"
                    value={analysisResult.declarations?.consumer_care?.phone}
                  />

                  <DeclarationRow
                    label="Unit Sale Price"
                    value={fmtMrp(analysisResult.declarations?.unit_sale_price)}
                  />

                  <DeclarationRow
                    label="Address"
                    value={analysisResult.declarations?.address?.value}
                  />

                </div>

              </div>


              {/* Raw OCR */}
              <details className="text-xs sm:text-sm">

                <summary className="cursor-pointer text-gray-600 hover:text-primary-blue">
                  View raw OCR text ({analysisResult.ocr_results?.length || 0} items)
                </summary>

                <div className="mt-2 max-h-48 overflow-y-auto space-y-1">

                  {analysisResult.ocr_results?.map((item, index) => (
                    <div
                      key={index}
                      className="p-1.5 bg-gray-50 rounded text-[10px] sm:text-xs flex items-center justify-between gap-2"
                    >

                      <span className="truncate">
                        {item.text}
                      </span>

                      <span className="text-gray-500 shrink-0">
                        {Math.round((item.confidence || 0) * 100)}%
                      </span>

                    </div>
                  ))}

                </div>

              </details>

            </div>
          )}

        </div>

      </div>

    </div>
  );
};


const DeclarationRow = ({ label, value }) => (
  <div className="flex justify-between gap-2 p-2 bg-gray-50 rounded border border-gray-100">

    <span className="text-gray-600 shrink-0">
      {label}
    </span>

    <span
      className={`font-medium text-right truncate ${
        value ? 'text-gray-800' : 'text-gray-400'
      }`}
    >
      {value || '—'}
    </span>

  </div>
);


const fmtMrp = (m) => {
  if (!m || m.value == null) return null;

  return `₹${m.value}${m.inclusive_of_taxes ? ' (incl. taxes)' : ''}`;
};


const fmtQty = (q) => {
  if (!q || q.value == null) return null;

  return `${q.value} ${q.unit || ''}`.trim();
};


export default NewInspection;
