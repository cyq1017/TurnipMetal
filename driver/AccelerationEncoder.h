// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#import "CommandBuffer.h"
#import "CounterSamples.h"

NS_ASSUME_NONNULL_BEGIN

@interface AdrenoAccelerationEncoder : _MTLCommandEncoder <MTLAccelerationStructureCommandEncoder>
- (instancetype)initWithCommandBuffer:(AdrenoCommandBuffer *)commandBuffer samples:(PassSamples)samples;
@end

NS_ASSUME_NONNULL_END
