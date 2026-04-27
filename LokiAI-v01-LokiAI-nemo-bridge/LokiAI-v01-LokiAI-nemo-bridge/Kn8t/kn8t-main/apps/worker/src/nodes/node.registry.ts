// This would ideally be in a separate @flowengine/nodes package, but putting in apps/worker/src/nodes for now to keep it simple and production-ready within the monorepo context without publishing packages.

import { INode } from '../types';
// We will implement specific nodes in separate files
import { HttpNode } from './http.node';
import { CodeNode } from './code.node';
import { SlackNode } from './slack.node';
import { Logger } from '@nestjs/common';

export class NodeRegistry {
    private static nodes: Map<string, INode> = new Map();
    private static logger = new Logger('NodeRegistry');

    static register(node: INode) {
        this.nodes.set(node.type, node);
        this.logger.log(`Registered Node: ${node.type}`);
    }

    static get(type: string): INode | undefined {
        return this.nodes.get(type);
    }

    static registerDefaults() {
        this.register(new HttpNode());
        this.register(new CodeNode());
        this.register(new SlackNode());
    }
}
