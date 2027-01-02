/*
 * Copyright (c) 2010-2024 Contributors to the openHAB project
 *
 * See the NOTICE file(s) distributed with this work for additional
 * information.
 *
 * This program and the accompanying materials are made available under the
 * terms of the Eclipse Public License 2.0 which is available at
 * http://www.eclipse.org/legal/epl-2.0
 *
 * SPDX-License-Identifier: EPL-2.0
 */

package org.openhab.habdroid.wear.ui

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.wear.compose.foundation.lazy.TransformingLazyColumnItemScope
import androidx.wear.compose.material3.ListHeader
import androidx.wear.compose.material3.ListHeaderDefaults
import androidx.wear.compose.material3.LocalTextStyle
import androidx.wear.compose.material3.SurfaceTransformation
import androidx.wear.compose.material3.Text
import androidx.wear.compose.material3.TextDefaults
import androidx.wear.compose.material3.lazy.TransformationSpec
import androidx.wear.compose.material3.lazy.transformedHeight

/**
 * Modifier for list items using the full width. The minimum content padding makes sure that the first and last item can
 * be scrolled far enough to not be cut off by the edges of a round screen.
 */
fun TransformingLazyColumnItemScope.listItemModifier(
    transformationSpec: TransformationSpec,
    minTopContentPadding: Dp,
    minBottomContentPadding: Dp = minTopContentPadding
): Modifier = Modifier
    .fillMaxWidth()
    .transformedHeight(this, transformationSpec)
    .minimumVerticalContentPadding(top = minTopContentPadding, bottom = minBottomContentPadding)

@Composable
fun TransformingLazyColumnItemScope.TransformingListHeader(
    transformationSpec: TransformationSpec,
    content: @Composable () -> Unit
) {
    ListHeader(
        modifier = listItemModifier(
            transformationSpec = transformationSpec,
            minTopContentPadding = ListHeaderDefaults.minimumTopListContentPadding,
            minBottomContentPadding = ListHeaderDefaults.minimumBottomListContentPadding
        ),
        transformation = SurfaceTransformation(transformationSpec)
    ) {
        content()
    }
}

@Composable
fun TransformingLazyColumnItemScope.TransformingListText(
    text: String,
    transformationSpec: TransformationSpec,
    style: TextStyle = LocalTextStyle.current
) {
    Text(
        text = text,
        textAlign = TextAlign.Center,
        style = style,
        modifier = listItemModifier(
            transformationSpec = transformationSpec,
            minTopContentPadding = TextDefaults.minimumTopListContentPadding,
            minBottomContentPadding = TextDefaults.minimumBottomListContentPadding
        ).graphicsLayer {
            with(transformationSpec) {
                applyContentTransformation(scrollProgress)
            }
        }
    )
}
