import { useState, useCallback } from 'react';
import { useTelemetryStore } from '../store/useSessionStore';

interface TelemetryData {
  chronosScore?: number;
  echoScore?: number;
  irisScore?: number;
  lipsyncScore?: number;
  overallTrustScore?: number;
  timestamp: number;
}

interface TelemetryConfig {
  enabled?: boolean;
  interval?: number;
  onTelemetryUpdate?: (data: TelemetryData) => void;
}

export function useTelemetry(config: TelemetryConfig = {}) {
  const { enabled = true, onTelemetryUpdate } = config;
  const [isCollecting, setIsCollecting] = useState(false);
  const [lastData, setLastData] = useState<TelemetryData | null>(null);

  const updateTelemetry = useTelemetryStore((state) => state.updateTelemetry);

  const startCollection = useCallback(() => {
    if (isCollecting || !enabled) return;
    setIsCollecting(true);
    // Telemetry collection is now driven by usePhysics hook via sendTelemetry
    // No automatic fake data generation
  }, [isCollecting, enabled]);

  const stopCollection = useCallback(() => {
    setIsCollecting(false);
  }, []);

  const sendTelemetry = useCallback((data: Partial<TelemetryData>) => {
    const telemetryData: TelemetryData = {
      ...data,
      timestamp: Date.now(),
    } as TelemetryData;

    setLastData(telemetryData);
    updateTelemetry(telemetryData);
    onTelemetryUpdate?.(telemetryData);
  }, [updateTelemetry, onTelemetryUpdate]);

  return {
    isCollecting,
    lastData,
    startCollection,
    stopCollection,
    sendTelemetry,
  };
}
