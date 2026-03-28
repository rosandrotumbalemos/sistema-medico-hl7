'use client';

import { useRef, useState } from 'react';
import { Header } from '@/components/Header';

// ── Tipos de resposta do ML ──────────────────────────────────────────────────

interface SegmentationResult {
  mask_b64:      string;
  overlay_b64:   string;
  lung_area_pct: number;
  confidence:    number;
  demo_mode:     boolean;
}

interface EnhancementResult {
  enhanced_b64:  string;
  contrast_gain: number;
  snr_gain:      number;
  demo_mode:     boolean;
}

interface MLAnalyzeResponse {
  status:       string;
  segmentation: SegmentationResult | null;
  enhancement:  EnhancementResult  | null;
  error?:       string;
}

// ── Componente de métrica ────────────────────────────────────────────────────

function Metric({ label, value, unit = '' }: { label: string; value: string | number; unit?: string }) {
  return (
    <div className="bg-gray-50 rounded-lg p-3 text-center">
      <p className="text-xs text-gray-500 mb-1">{label}</p>
      <p className="text-lg font-bold text-gray-800">
        {value}<span className="text-sm font-normal text-gray-500 ml-1">{unit}</span>
      </p>
    </div>
  );
}

// ── Componente de imagem comparativa ─────────────────────────────────────────

function ImagePanel({
  title, b64, badge, badgeColor,
}: {
  title: string;
  b64: string;
  badge?: string;
  badgeColor?: string;
}) {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <div className="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
        <p className="text-sm font-semibold text-gray-700">{title}</p>
        {badge && (
          <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${badgeColor || 'bg-gray-100 text-gray-600'}`}>
            {badge}
          </span>
        )}
      </div>
      <div className="p-3 bg-black flex items-center justify-center" style={{ minHeight: 280 }}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={`data:image/png;base64,${b64}`}
          alt={title}
          className="max-h-72 max-w-full object-contain"
          style={{ imageRendering: 'pixelated' }}
        />
      </div>
    </div>
  );
}

// ── Página principal ──────────────────────────────────────────────────────────

export default function MLPage() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [preview,   setPreview]   = useState<string | null>(null);
  const [filename,  setFilename]  = useState('');
  const [loading,   setLoading]   = useState(false);
  const [result,    setResult]    = useState<MLAnalyzeResponse | null>(null);
  const [error,     setError]     = useState('');
  const [activeTab, setActiveTab] = useState<'segmentation' | 'enhancement'>('segmentation');

  // ── Selecionar imagem ──
  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setFilename(file.name);
    setResult(null);
    setError('');

    const reader = new FileReader();
    reader.onload = ev => setPreview(ev.target?.result as string);
    reader.readAsDataURL(file);
  }

  // ── Analisar ──
  async function handleAnalyze() {
    const file = inputRef.current?.files?.[0];
    if (!file) return;

    setLoading(true);
    setError('');
    setResult(null);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const res = await fetch('/api/ml/analyze', {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error((err as { detail?: string }).detail || `Erro ${res.status}`);
      }

      const data: MLAnalyzeResponse = await res.json();
      if (data.status === 'error') throw new Error(data.error || 'Erro no processamento ML.');
      setResult(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Erro desconhecido.');
    } finally {
      setLoading(false);
    }
  }

  // ── Reset ──
  function handleReset() {
    setPreview(null);
    setFilename('');
    setResult(null);
    setError('');
    if (inputRef.current) inputRef.current.value = '';
  }

  const seg = result?.segmentation;
  const enh = result?.enhancement;

  return (
    <div>
      <Header
        title="Análise de Imagem"
        subtitle="Segmentação de pulmões + realce de raio-X via IA"
      />

      {/* Upload */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
        <div className="flex items-start gap-6 flex-wrap">
          {/* Drop zone */}
          <div
            onClick={() => inputRef.current?.click()}
            className="flex-1 min-w-56 border-2 border-dashed border-gray-200 rounded-xl p-8 flex flex-col items-center justify-center cursor-pointer hover:border-primary-500 hover:bg-blue-50 transition-colors"
          >
            <span className="text-4xl mb-3">🩻</span>
            <p className="text-sm font-medium text-gray-700">
              {filename ? filename : 'Clique para selecionar'}
            </p>
            <p className="text-xs text-gray-400 mt-1">PNG, JPEG ou DICOM exportado como imagem</p>
            <input
              ref={inputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleFileChange}
            />
          </div>

          {/* Preview + botões */}
          {preview && (
            <div className="flex flex-col items-center gap-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={preview}
                alt="Preview"
                className="w-40 h-40 object-contain rounded-lg border border-gray-200 bg-black"
              />
              <div className="flex gap-2">
                <button
                  onClick={handleAnalyze}
                  disabled={loading}
                  className="px-5 py-2 bg-primary-700 text-white text-sm font-semibold rounded-lg hover:bg-primary-800 disabled:opacity-50 transition-colors"
                >
                  {loading ? 'Analisando...' : '🔬 Analisar'}
                </button>
                <button
                  onClick={handleReset}
                  className="px-4 py-2 bg-gray-100 text-gray-600 text-sm rounded-lg hover:bg-gray-200 transition-colors"
                >
                  Limpar
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Erro */}
        {error && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
            ⚠️ {error}
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="mt-4 flex items-center gap-3 text-sm text-gray-500">
            <div className="w-5 h-5 border-2 border-primary-600 border-t-transparent rounded-full animate-spin" />
            Processando com IA — segmentando pulmões e realçando imagem...
          </div>
        )}
      </div>

      {/* Resultados */}
      {result && seg && enh && (
        <>
          {/* Banner demo */}
          {(seg.demo_mode || enh.demo_mode) && (
            <div className="mb-4 px-4 py-3 bg-yellow-50 border border-yellow-200 rounded-xl text-sm text-yellow-800 flex items-center gap-2">
              <span>⚠️</span>
              <span>
                <strong>Modo demo:</strong> os modelos estão sem pesos treinados.
                Os resultados são sintéticos para demonstração do pipeline.
              </span>
            </div>
          )}

          {/* Tabs */}
          <div className="flex gap-2 mb-4">
            <button
              onClick={() => setActiveTab('segmentation')}
              className={`px-5 py-2 rounded-lg text-sm font-medium transition-colors ${
                activeTab === 'segmentation'
                  ? 'bg-primary-700 text-white'
                  : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
              }`}
            >
              🫁 Segmentação de Pulmões
            </button>
            <button
              onClick={() => setActiveTab('enhancement')}
              className={`px-5 py-2 rounded-lg text-sm font-medium transition-colors ${
                activeTab === 'enhancement'
                  ? 'bg-primary-700 text-white'
                  : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
              }`}
            >
              ✨ Realce de Imagem
            </button>
          </div>

          {/* Tab: Segmentação */}
          {activeTab === 'segmentation' && (
            <>
              {/* Métricas */}
              <div className="grid grid-cols-3 gap-3 mb-4">
                <Metric label="Área Pulmonar" value={seg.lung_area_pct} unit="%" />
                <Metric label="Confiança" value={(seg.confidence * 100).toFixed(1)} unit="%" />
                <Metric label="Modo" value={seg.demo_mode ? 'Demo' : 'Real'} />
              </div>

              {/* Imagens */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <ImagePanel
                  title="Máscara de Segmentação"
                  b64={seg.mask_b64}
                  badge="Binária"
                  badgeColor="bg-gray-100 text-gray-700"
                />
                <ImagePanel
                  title="Overlay — Pulmões Destacados"
                  b64={seg.overlay_b64}
                  badge="Visualização"
                  badgeColor="bg-blue-100 text-blue-700"
                />
              </div>
            </>
          )}

          {/* Tab: Realce */}
          {activeTab === 'enhancement' && (
            <>
              {/* Métricas */}
              <div className="grid grid-cols-3 gap-3 mb-4">
                <Metric label="Ganho de Contraste" value={enh.contrast_gain.toFixed(3)} unit="×" />
                <Metric label="Ganho SNR" value={enh.snr_gain.toFixed(3)} unit="×" />
                <Metric label="Modo" value={enh.demo_mode ? 'Demo' : 'Real'} />
              </div>

              {/* Imagens */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {preview && (
                  <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
                    <div className="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
                      <p className="text-sm font-semibold text-gray-700">Original</p>
                      <span className="text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-600">Entrada</span>
                    </div>
                    <div className="p-3 bg-black flex items-center justify-center" style={{ minHeight: 280 }}>
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={preview}
                        alt="Original"
                        className="max-h-72 max-w-full object-contain"
                      />
                    </div>
                  </div>
                )}
                <ImagePanel
                  title="Imagem Realçada"
                  b64={enh.enhanced_b64}
                  badge="Processada pela IA"
                  badgeColor="bg-green-100 text-green-700"
                />
              </div>
            </>
          )}
        </>
      )}

      {/* Estado inicial */}
      {!result && !loading && !preview && (
        <div className="text-center py-16 text-gray-400">
          <div className="text-6xl mb-4">🩻</div>
          <p className="text-lg font-medium text-gray-500">Selecione uma imagem de raio-X</p>
          <p className="text-sm mt-1">PNG ou JPEG — o sistema irá segmentar os pulmões e realçar a imagem</p>
        </div>
      )}
    </div>
  );
}
