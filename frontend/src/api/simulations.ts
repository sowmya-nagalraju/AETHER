
import { apiRequest } from './client'

import type {
  WaterAllocationOutput,
  WaterAllocationRequest,
} from '../features/experiments/simulationTypes'

export function runWaterAllocationSimulation(
  versionId: number,
  data: WaterAllocationRequest = {},
): Promise<WaterAllocationOutput> {
  return apiRequest<WaterAllocationOutput>(
    `/api/environment-versions/${versionId}/simulate`,
    {
      method: 'POST',
      body: data,
    },
  )
}
